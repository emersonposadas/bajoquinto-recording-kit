"""Mediciones locales sin modificar los medios (FFmpeg/ffprobe)."""
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from fractions import Fraction


def execute(args):
    if not shutil.which(args[0]):
        raise RuntimeError('Dependencia ausente: ' + args[0])
    p = subprocess.run(args, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(args[0] + ' no pudo analizar el archivo (entrada inválida o decodificación fallida).')
    return p


def probe(path):
    return json.loads(execute(['ffprobe', '-v', 'error', '-show_streams', '-show_format',
                              '-of', 'json', str(Path(path).resolve(strict=True))]).stdout)


def number(value):
    n = float(value)
    return n if math.isfinite(n) else None


def validate(path, music=None):
    path = Path(path).resolve(strict=True)
    p = probe(path)
    streams = [s for s in p['streams'] if s['codec_type'] == 'audio']
    if len(streams) != 1:
        raise ValueError('Se requiere exactamente un flujo de audio.')
    s = streams[0]
    duration = float(s.get('duration', p['format'].get('duration', 0)))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Duración ausente o inválida.')
    if music and not (all(math.isfinite(x) for x in music) and 0 <= music[0] < music[1] <= duration):
        raise ValueError('Rango musical inválido (segundos desde inicio del archivo).')
    log = execute(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-v', 'info', '-i', str(path),
                   '-map', '0:a:0', '-af', 'astats=metadata=0:reset=0,ebur128=peak=true', '-f', 'null', '-']).stderr
    summary = log.rsplit('Summary:', 1)[-1]
    overall = log.rsplit('Overall', 1)[-1]
    def metric(pattern, text):
        match = re.search(pattern, text)
        return number(match[1]) if match else None
    metrics = dict(lufs_i=metric(r'I:\s+([-\w.]+) LUFS', summary),
                   true_peak_dbtp=metric(r'Peak:\s+([-\w.]+) dBFS', summary),
                   sample_peak_dbfs=metric(r'Peak level dB:\s+([-\w.]+)', overall),
                   rms_dbfs=metric(r'RMS level dB:\s+([-\w.]+)', overall))
    silent = 'Peak level dB: -inf' in overall
    if silent or (metrics['lufs_i'] is not None and metrics['lufs_i'] <= -70):
        metrics['lufs_i'] = None
    report = dict(codec=s.get('codec_name'), sample_rate=int(s['sample_rate']), channels=s['channels'],
                  bits=int(s.get('bits_per_raw_sample') or s.get('bits_per_sample') or 0), duration_seconds=duration,
                  metrics=metrics, silence=silent, warnings=[], unavailable=[],
                  limitations=['True peak estimado por sobremuestreo ebur128; no prueba ausencia de clipping analógico previo.',
                               'Pico a escala es indicio, no diagnóstico de distorsión histórica.'])
    warnings = report['warnings']
    if p['format'].get('format_name') != 'wav' or report['codec'] not in ('pcm_s24le', 'pcm_s16le') or report['sample_rate'] != 48000 or report['channels'] != 2:
        warnings.append('Formato distinto del perfil de entrega WAV PCM24/16, 48 kHz, estéreo.')
    for key, value in metrics.items():
        if value is None:
            report['unavailable'].append(key + (' (silencio)' if silent else ' (no disponible)'))
    peak = metrics['sample_peak_dbfs']
    report['clipping_indication'] = peak is not None and peak >= -0.001
    if report['clipping_indication']:
        warnings.append('Muestras a escala o por encima: revisar clipping.')
    if metrics['true_peak_dbtp'] is not None and metrics['true_peak_dbtp'] > -1:
        warnings.append('True peak supera −1 dBTP.')
    loudness = metrics['lufs_i']
    if music:
        segment = execute(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', str(path), '-map', '0:a:0',
                           '-af', f'atrim=start={music[0]}:end={music[1]},asetpts=PTS-STARTPTS,astats=metadata=0:reset=0,ebur128=peak=true', '-f', 'null', '-']).stderr
        loudness = metric(r'I:\s+([-\w.]+) LUFS', segment.rsplit('Summary:', 1)[-1])
        if loudness is not None and loudness <= -70:
            loudness = None
        if loudness is None:
            report['unavailable'].append('music.lufs_i (silencio, bajo la puerta EBU o rango insuficiente)')
        report['music'] = dict(start=music[0], end=music[1], lufs_i=loudness)
    if loudness is None or not -14 <= loudness <= -12:
        warnings.append('Sonoridad fuera de referencia −14 a −12 LUFS-I; no normalizar automáticamente.')
    report['exit_code'] = 2 if warnings or report['unavailable'] else 0
    return report


def sync(video, audio, am, vm, uncertainty=0.0):
    vp, ap = probe(video), probe(audio)
    vs = next((s for s in vp['streams'] if s['codec_type'] == 'video'), None)
    aus = next((s for s in ap['streams'] if s['codec_type'] == 'audio'), None)
    if vs is None or aus is None:
        raise ValueError('Se requieren video y audio válidos.')
    if not all(math.isfinite(x) for x in [*am, *vm, uncertainty]) or uncertainty < 0 or min(*am, *vm) < 0:
        raise ValueError('Marcas e incertidumbre deben ser finitas y no negativas.')
    ta, tv = am[1]-am[0], vm[1]-vm[0]
    if ta <= 0 or tv <= 0:
        raise ValueError('Los intervalos entre marcas deben ser positivos.')
    for marks, data in [(am, ap), (vm, vp)]:
        if marks[1] > float(data['format']['duration']):
            raise ValueError('Marca fuera de duración del medio.')
    try:
        fps = float(Fraction(vs.get('avg_frame_rate', '0/0')))
    except (ValueError, ZeroDivisionError):
        raise ValueError('FPS no disponible.') from None
    if fps <= 0:
        raise ValueError('FPS no disponible.')
    drift, offset = tv-ta, am[0]-vm[0]
    return dict(offset_seconds=offset, drift_seconds=drift, ppm=(tv/ta-1)*1e6,
                drift_samples_48000=drift*48000, drift_frames=drift*fps, fps=fps,
                offset_samples_48000=offset*48000, offset_frames=offset*fps,
                video_speed_factor=tv/ta, video_to_audio_scale=ta/tv,
                video_to_audio_intercept=am[0]-vm[0]*ta/tv,
                uncertainty_seconds=uncertainty, confidence='manual; sin verificación automática',
                starts={ 'video': vs.get('start_time'), 'audio': aus.get('start_time'),
                         'camera_audio': [s.get('start_time') for s in vp['streams'] if s['codec_type']=='audio']},
                limitations=['Marcas en segundos desde origen de cada timeline, no PTS absolutos.',
                              'Dos marcas no detectan deriva irregular. Verificar inicio, medio y final.',
                              'FPS medio no certifica CFR; no se corrigió ni transcodificó ningún medio.'])


def display(report, as_json=False):
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        for key, value in report.items():
            print(f'{key}: {value}')
