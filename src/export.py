"""Cuantización de una mezcla float ya renderizada; no normaliza ni limita."""
import math
from pathlib import Path
from .analysis import probe, execute, validate


def export_wav(source, destination, start, end, bits=24, gain_db=0):
    source=Path(source).resolve(strict=True)
    destination=Path(destination).absolute()
    if destination.exists():
        raise ValueError('El destino ya existe; no se sobrescribe.')
    p=probe(source)
    streams=[s for s in p['streams'] if s['codec_type']=='audio']
    if len(streams)!=1:
        raise ValueError('Se requiere una mezcla con un flujo de audio.')
    s=streams[0]
    if s.get('codec_name') not in ('pcm_f32le','pcm_f64le') or s.get('sample_rate')!='48000' or s.get('channels')!=2:
        raise ValueError('Exportar primero Master estéreo desde Ardour a WAV float/48 kHz, sin dither.')
    duration=float(s.get('duration',p['format'].get('duration',0)))
    if not all(math.isfinite(x) for x in (start,end,gain_db)) or not 0<=start<end<=duration or gain_db>0:
        raise ValueError('Rango inválido o ganancia positiva: solo atenuación explícita, sin normalización.')
    # Rango alineado a muestras, sin modificar tiempos ni frecuencia.
    first,last=round(start*48000),round(end*48000)
    if last<=first:
        raise ValueError('Rango menor que una muestra.')
    execute(['ffmpeg','-nostdin','-v','error','-n','-i',str(source),'-map','0:a:0','-vn',
             '-af',f'atrim=start_sample={first}:end_sample={last},asetpts=PTS-STARTPTS,volume={gain_db}dB:precision=double,aresample=48000:osf={"s32" if bits==24 else "s16"}:dither_method=triangular:output_sample_bits={bits}',
             '-c:a',f'pcm_s{bits}le',str(destination)])
    result=validate(destination)
    result['export']={'profile':'BajoQuinto_Reels_Professional','bits':bits,'gain_db':gain_db,
                      'source_offset_seconds':first/48000,'samples':last-first,'dither':'TPDF, una cuantización desde float',
                      'limiter':False,'normalization':False}
    return result
