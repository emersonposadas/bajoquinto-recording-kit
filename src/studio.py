"""Preparación local no destructiva de proyectos de grabación."""
import argparse
from contextlib import contextmanager
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET


@contextmanager
def progress(label):
    """Indicador de actividad sin inventar porcentajes ni tiempo restante."""
    stream = sys.stderr
    animated = stream.isatty()
    stopped = threading.Event()
    started = time.monotonic()

    def draw():
        frame = 0
        while not stopped.is_set():
            position = frame % 15
            bar = ' ' * position + '====' + ' ' * (14 - position)
            elapsed = int(time.monotonic() - started)
            stream.write(f'\r[{bar}] {label} ({elapsed}s)')
            stream.flush()
            frame += 1
            stopped.wait(0.12)

    worker = None
    if animated:
        worker = threading.Thread(target=draw, daemon=True)
        worker.start()
    else:
        print(f'{label}…', file=stream, flush=True)
    try:
        yield
    finally:
        stopped.set()
        if worker is not None:
            worker.join()
            stream.write('\n')
            stream.flush()


def run(args, log):
    labels = {
        'yt-dlp': 'Descargando audio',
        'ffmpeg': 'Preparando WAV',
        'ffprobe': 'Verificando formato',
        'ardour9-new_session': 'Creando sesión Ardour',
        'ardour9-lua': 'Configurando sesión y referencia',
    }
    with progress(labels.get(Path(args[0]).name, 'Procesando')):
        result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    # No guardar salida de yt-dlp: puede contener información de autenticación.
    if Path(args[0]).name != 'yt-dlp':
        with log.open('a', encoding='utf-8') as stream:
            stream.write(result.stdout)
            stream.write(result.stderr)
    if result.returncode:
        raise RuntimeError(f'{Path(args[0]).name} falló (código {result.returncode}). '
                           'Comprueba dependencias, acceso y perfil del navegador; se conservaron los archivos parciales.')
    return result.stdout


def import_backing(session, backing, log):
    """Bootstrap de fuentes XML 7003; Ardour completa y valida el estado por Lua.

    Solo se invoca sobre la sesión nueva y vacía creada en esta ejecución.
    La API Lua local no expone importación de archivos fuera del editor.
    """
    tree = ET.parse(session)
    root = tree.getroot()
    if root.get('version') != '7003' or root.get('sample-rate') != '48000':
        raise RuntimeError('Formato de sesión no verificado para importación automática.')
    route = root.find("./Routes/Route[@name='Cancion_Original']")
    playlist = root.find("./Playlists/Playlist[@id='" + route.get('audio-playlist') + "']")
    if playlist is None or playlist.findall('Region'):
        raise RuntimeError('La pista de referencia no está vacía; no se sobrescribe.')
    directories = list((session.parent / 'interchange').glob('*/audiofiles'))
    if len(directories) != 1:
        raise RuntimeError('Directorio de medios ambiguo.')
    probe = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(backing)], log))
    audio = probe['streams'][0]
    channels = int(audio['channels'])
    if audio['codec_name'] != 'pcm_f32le' or audio['sample_rate'] != '48000' or channels not in (1, 2):
        raise RuntimeError('Se requiere WAV float de 48 kHz, mono o estéreo.')
    media = directories[0] / 'studio_backing.wav'
    if media.exists():
        raise RuntimeError('Ya existe el medio de referencia; no se sobrescribe.')
    # La altura pertenece al Editor, ausente de ardour9-lua headless.
    # Estructura GUI contrastada con una sesión guardada por Ardour 9.
    # Solo metadatos visuales de las rutas recién creadas; nunca copiar UI personal.
    gui = root
    for tag in ('Extra', 'UI', 'GUIObjectState'):
        child = gui.find(tag)
        if child is None:
            child = ET.SubElement(gui, tag)
        gui = child
    for name in ('Master', 'Cancion_Original', 'Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda'):
        route = root.find(f"./Routes/Route[@name='{name}']")
        object_id = 'rtav ' + route.attrib['id']
        node = gui.find(f"./Object[@id='{object_id}']")
        if node is None:
            node = ET.SubElement(gui, 'Object', {'id': object_id})
        node.set('height', '66' if name == 'Master' else '116')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup = session.with_name(session.name + '.' + stamp + '.bak')
    shutil.copy2(session, backup)
    with progress('Copiando referencia a la sesión'):
        shutil.copy2(backing, media)
    next_id = max(int(e.get('id')) for e in root.iter() if e.get('id', '').isdigit()) + 100
    attributes = {'id': str(next_id + channels), 'name': 'Cancion_Original', 'type': 'audio',
                  'channels': str(channels), 'start': 'a0', 'length': 'a0@a0'}
    for channel in range(channels):
        source_id = str(next_id + channel)
        ET.SubElement(root.find('Sources'), 'Source', {
            'id': source_id, 'name': media.name, 'type': 'audio',
            'channel': str(channel), 'flags': '', 'natural-position': 'a0'})
        attributes[f'source-{channel}'] = source_id
        attributes[f'master-source-{channel}'] = source_id
    ET.SubElement(playlist, 'Region', attributes)
    root.set('id-counter', str(next_id + channels + 1))
    pending = session.with_suffix('.studio.tmp')
    try:
        tree.write(pending, encoding='UTF-8', xml_declaration=True)
        ET.parse(pending)
        os.replace(pending, session)
        result = run(['ardour9-lua', str(Path(__file__).with_name('import_backing.lua')),
                      str(session.parent), session.stem], log)
        if 'STUDIO_IMPORT_OK ' not in result:
            raise RuntimeError('Ardour no confirmó la importación.')
    except BaseException:
        shutil.copy2(backup, pending)
        os.replace(pending, session)
        # Conservar medio y respaldo ante errores; no borrar datos del proyecto.
        raise


def configure_inputs(session, mic_input=None):
    """Guardar el ruteo configurado solo en la sesión nueva, nunca en una abierta."""
    from .routing import load_routing, connection_backend
    config = load_routing()
    from .routing import microphone_port
    mic_input = microphone_port(config, mic_input)
    track_names = ('Cancion_Original', 'Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda')
    backend_key = connection_backend(config)
    tree = ET.parse(session)
    root = tree.getroot()
    for name in track_names:
        io = root.find(f"./Routes/Route[@name='{name}']/IO[@direction='Input']")
        if io is None:
            raise RuntimeError(f'No se encontró la entrada de {name}.')
        ports = io.findall('Port')
        if name in ('Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda') and len(ports) != 1:
            raise RuntimeError('La pista de captura debe tener una entrada mono.')
        for port in ports:
            for connection in list(port):
                if connection.tag in ('Connection', 'ExtConnection'):
                    port.remove(connection)
            if name == 'Bajo_Quinto' or (name in ('Microfono', 'Voz', 'Voz_Segunda') and mic_input is not None):
                ET.SubElement(port, 'ExtConnection', {
                    'for': backend_key, 'other': mic_input if name in ('Microfono', 'Voz', 'Voz_Segunda') else config['instrument_input']})
    # Reconstruir únicamente las conexiones de la sesión nueva.
    master = root.find("./Routes/Route[@name='Master']")
    master_inputs = master.findall("./IO[@direction='Input']/Port")
    master_outputs = master.findall("./IO[@direction='Output']/Port")
    if len(master_inputs) != 2 or len(master_outputs) != 2:
        raise RuntimeError('Master debe ser estéreo.')
    for port in master_inputs + master_outputs:
        for connection in list(port):
            if connection.tag in ('Connection', 'ExtConnection'):
                port.remove(connection)
    for port, target in zip(master_outputs, config['master_outputs']):
        ET.SubElement(port, 'ExtConnection', {'for': backend_key, 'other': target})
    for name in track_names:
        ports = root.findall(f"./Routes/Route[@name='{name}']/IO[@direction='Output']/Port")
        if len(ports) != 2:
            raise RuntimeError(f'Salida estéreo requerida: {name}')
        for port, target in zip(ports, master_inputs):
            for connection in list(port):
                if connection.tag in ('Connection', 'ExtConnection'):
                    port.remove(connection)
            ET.SubElement(port, 'Connection', {'other': target.get('name')})
            ET.SubElement(target, 'Connection', {'other': port.get('name')})
    if config['backend'] == 'ALSA':
        hints = root.find('EngineHints')
        if hints is None:
            hints = ET.SubElement(root, 'EngineHints')
        hints.attrib.clear()
        hints.attrib.update({'backend': 'ALSA', 'input-device': config['device'], 'output-device': config['device']})
        state = root.find('EngineState')
        if state is None:
            state = ET.SubElement(root, 'EngineState')
        state.clear()
        ET.SubElement(state, 'PortEngine', dict(hints.attrib, driver=''))
        click_ports = root.findall('./Click/IO/Port')
        if click_ports and len(click_ports) != 2:
            raise RuntimeError('Salida de metrónomo no reconocida.')
        for port, target in zip(click_ports, config['master_outputs']):
            for connection in list(port):
                if connection.tag in ('Connection', 'ExtConnection'):
                    port.remove(connection)
            ET.SubElement(port, 'ExtConnection', {'for': backend_key, 'other': target})
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    shutil.copy2(session, session.with_name(session.name + '.' + stamp + '.bak'))
    pending = session.with_suffix('.studio.tmp')
    tree.write(pending, encoding='UTF-8', xml_declaration=True)
    ET.parse(pending)
    os.replace(pending, session)


def finish(project, name, profile="integrated", mic_input=None):
    project = project.resolve()
    session_dir = project / 'session'
    if session_dir.exists():
        raise RuntimeError('Ya existe session/; no se modificó. Revisa la sesión existente.')
    if not (project / 'backing.wav').is_file():
        raise RuntimeError('Falta backing.wav en el proyecto.')
    commands = [shutil.which(tool) for tool in ('ardour9-new_session', 'ardour9-lua')]
    if not all(commands):
        raise RuntimeError('Faltan ardour9-new_session o ardour9-lua.')
    from .calibration import prepare_recording
    from .routing import load_routing, microphone_port
    mic_input = microphone_port(load_routing(), mic_input)
    prepare_recording()
    log = project / 'preparation.log'
    run([commands[0], '-s', '48000', '-m', '2', str(session_dir), name], log)
    session = session_dir / (name + '.ardour')
    if not session.is_file():
        raise RuntimeError('Ardour no creó la sesión, aunque pueda devolver código 0. Consulta preparation.log; el audio se conserva.')
    run([commands[1], str(Path(__file__).with_name('create_tracks.lua')), str(session_dir), name,
         str(Path(__file__).with_name('vocal_eq.lua'))], log)
    root = ET.parse(session).getroot()
    names = {route.get('name') for route in root.findall('./Routes/Route')}
    if not {'Master', 'Cancion_Original', 'Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda'} <= names:
        raise RuntimeError('Sesión incompleta: faltan pistas. Consulta preparation.log.')
    import_backing(session, project / 'backing.wav', log)
    if profile in ('professional', 'featured'):
        result = run([commands[1], str(Path(__file__).with_name('professional.lua')), str(session_dir), name, profile], log)
        if 'STUDIO_PROFESSIONAL_OK' not in result:
            raise RuntimeError('No se pudo verificar la variante profesional; se conserva carpeta parcial.')
    if profile == 'integrated':
        result = run([commands[1], str(Path(__file__).with_name('integrated.lua')), str(session_dir), name], log)
        if 'STUDIO_INTEGRATED_OK' not in result:
            raise RuntimeError('No se pudo verificar el balance integrado; se conserva carpeta parcial.')
    result = run([commands[1], str(Path(__file__).with_name('mixer_scenes.lua')),
                  str(session_dir), name, 'current'], log)
    if 'STUDIO_SCENES_OK' not in result:
        raise RuntimeError('No se pudieron verificar las escenas; se conserva carpeta parcial.')
    scenes = ET.parse(session).findall('./MixerScenes/MixerScene')
    if {s.get('index'): s.get('name') for s in scenes} != {'0': 'GRABAR', '1': 'EXPORTAR REEL'}:
        raise RuntimeError('Escenas de mezclador incompletas; se conserva carpeta parcial.')
    configure_inputs(session, mic_input)
    (session.parent / 'export').mkdir(exist_ok=True)
    instructions = project / 'LEEME.txt'
    if instructions.exists():
        from datetime import datetime, timezone
        backup = instructions.with_name('LEEME-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.bak')
        shutil.copy2(instructions, backup)
    backing_db = '−32,37' if profile == 'integrated' else ('−21,32' if profile == 'featured' else '−12,10')
    instructions.write_text(
        'Sesión Ardour creada en session/: cinco pistas y Master, 48 kHz.\n'
        'Exportaciones: session/export/, carpeta predeterminada de Ardour.\n'
        'Escenas del Mezclador: 1 GRABAR, 2 EXPORTAR REEL (clic en el número).\n'
        'GRABAR conserva el estado inicial del perfil: ajustar escucha y guardar de nuevo esa escena.\n'
        'EXPORTAR REEL recupera el balance del perfil, sin solos, desarmado y MonitorDisk; voces silenciadas.\n'
        'Las escenas no cambian bypass, playlists, rango ni formato. Revisar automatización y picos.\n'
        'Conservar la carpeta completa del proyecto al moverla o respaldarla.\n'
        f'Referencia copiada en Cancion_Original a 5 s, fader {backing_db} dB, sin efectos activos.\n'
        'Entrada y salidas Master guardadas según el backend de la configuración privada.\n'
        'ALSA: seleccionar la misma interfaz de entrada/salida en Ardour; calibrar allí con cable de retorno.\n'
        'La CLI no mide latencia ni traslada compensaciones entre backends.\n'
        'Bajo_Quinto: Monitorizar disco; activar Direct Monitor físicamente para escuchar la entrada sin duplicación.\n'
        'Cancion_Original sin entradas físicas. Verificar medidor y salida Master antes de grabar.\n'
        'Bajo_Quinto incluye ACE EQ activo con ajustes iniciales; referencia sin efectos.\n'
        'Ganancia física de entrada manual: comprobar picos de −12 a −6 dBFS. No se verificó hardware ni sincronía.\n', encoding='utf-8')
    with instructions.open('a', encoding='utf-8') as stream:
        stream.write(('Microfono: mono, sin plugins, MonitorDisk, desarmado, fader −3 dB.\n' if profile == 'integrated' else 'Microfono: mono, sin plugins, MonitorDisk, desarmado, fader inicialmente −∞.\n')
                         + 'Armar Bajo_Quinto y Microfono para grabar simultáneamente; comprobar Input 2 físicamente.\n'
                         'El fader no reduce la captura seca ni el Direct Monitor. Subir gradualmente al mezclar.\n'
                         'Revisar fase en mono y picos del Master; conservar marcas y posiciones originales.\n')
    with instructions.open('a', encoding='utf-8') as stream:
        stream.write('Voz (principal) y Voz_Segunda: cada una mono centrada, misma entrada que Microfono, ACE EQ vocal suave, captura seca, MonitorDisk, desarmada, fader −12 dB.\n'
                     'EQ principal: 500 Hz −1,5 dB y 2500 Hz +1 dB; segunda: 350 Hz −1,5 dB, 600 Hz −1 dB y 2500 Hz +0,5 dB.\n'
                     'EQ antes del fader, ganancia interna 0 dB; sin compresión, reverb ni filtro de graves añadido.\n'
                     'Punto de partida por análisis: comparar con bypass a igual volumen y ajustar según escucha; no es una EQ universal.\n'
                     'Para cada pasada vocal, armar solo Voz o Voz_Segunda y desarmar las demás; escuchar acompañamiento y tomas previas por auriculares.\n'
                     'Las dos voces y Microfono reciben la misma señal: armarlas juntas duplica la captura, no separa voz e instrumento.\n'
                     'Ajustar ganancia física cantando el pasaje más fuerte; escuchar por Direct Monitor sin duplicación.\n'
                     'Exportar Master: silenciar las pistas no deseadas; desarmarlas no silencia tomas previas.\n'
                     'Quinto+pista: silenciar ambas voces. Quinto+voz: silenciar canción y segunda voz.\n'
                     'Quinto+dos voces: silenciar canción. Quinto+pista+dos voces: incluir las cinco pistas.\n'
                     'Microfono aporta la toma acústica del quinto solo si corresponde; revisar cada mezcla y conservar rango/marcas.\n'
                     'El fader vocal es provisional; revisar picos del Master (integrated conserva Trim +11 dB) y validar la mezcla.\n')
    if mic_input is None:
        with instructions.open('a', encoding='utf-8') as stream:
            stream.write('Microfono, Voz y Voz_Segunda sin entrada asignada: seleccionar Input 2 en Ardour antes de armar.\n')
        print('Aviso: Microfono, Voz y Voz_Segunda sin entrada asignada; selecciona Input 2 en Ardour.')
    if profile == 'integrated':
        with instructions.open('a', encoding='utf-8') as stream:
            stream.write('Balance integrado aprobado: pastilla 0 dB con EQ A, micro −3 dB, Master fader 0 dB y Trim +11 dB.\n'
                         'Sin compresor, reverb ni limitador adicionales. No volver a sumar +11 dB al exportar.\n'
                         'Comprobar picos con cada toma/canción; los niveles no garantizan ausencia de clipping.\n')
    if profile == 'professional':
        with instructions.open('a', encoding='utf-8') as stream:
            stream.write('Variante profesional: EQ B, HPF, compresor, EQ complementaria, reverb estéreo y limitador en bypass.\n'
                         'Para comparar B, desactivar EQ A; no sumar ambas. Ajustar threshold con toma real.\n'
                         'Master: ganancia previa dentro del limitador; mantener fader posterior a 0 dB. Medir WAV final.\n')
    if profile == 'featured':
        with instructions.open('a', encoding='utf-8') as stream:
            stream.write('Perfil featured: acompañamiento −21,32 dB; instrumento y Master 0 dB.\n'
                         'EQ A y HPF con Enable interno apagado; EQ B y compresor activos; threshold 0 dB, automatización Off.\n'
                         'Reverb y EQ complementaria en bypass. Limitador true peak activo, entrada +10 dB aproximadamente.\n'
                         'Para reproducir el margen del WAV B aprobado: exportar float y usar export-wav --gain-db -0.3.\n'
                         'Estos valores son un punto de partida; medir y ajustar cada canción y toma.\n')
    print(f'Sesión Ardour creada: {session}\nReferencia importada en Cancion_Original: 5 s, {backing_db} dB, sin efectos activos.')


def create(args):
    name = args.name
    if name in ('.', '..') or not name.strip() or '/' in name or '\\' in name:
        raise ValueError('--name debe ser un nombre de carpeta, sin separadores.')
    remote = args.source.startswith(('https://', 'http://'))
    source = None if remote else Path(args.source).expanduser().resolve(strict=True)
    required = ['ffmpeg', 'ffprobe', 'ardour9-new_session', 'ardour9-lua'] + (['yt-dlp'] if remote else [])
    commands = {name: shutil.which(name) for name in required}
    missing = [name for name, path in commands.items() if path is None]
    if missing:
        raise RuntimeError('Faltan dependencias: ' + ', '.join(missing))
    from .routing import load_routing, microphone_port
    microphone_port(load_routing(), args.mic_input)
    project = Path.cwd() / name
    project.mkdir(exist_ok=False)
    log = project / 'preparation.log'
    log.touch()
    if remote:
        downloaded = project / 'source'
        downloaded.mkdir()
        command = [commands['yt-dlp'], '--ignore-config', '--no-playlist', '-f', 'bestaudio',
                   '--remote-components', 'ejs:npm', '--no-overwrites',
                   '-o', str(downloaded / 'source.%(ext)s'), '--print', 'after_move:filepath']
        if args.cookies_from_browser:
            command += ['--cookies-from-browser', args.cookies_from_browser]
        output = run(command + ['--', args.source], log)
        paths = [Path(line) for line in output.splitlines() if line.strip()]
        if len(paths) != 1 or not paths[0].is_file() or paths[0].resolve().parent != downloaded.resolve():
            raise RuntimeError('No se pudo identificar inequívocamente la fuente descargada.')
        source = paths[0]
    else:
        copied = project / ('source' + source.suffix)
        with progress('Copiando audio local'):
            shutil.copy2(source, copied)
        source = copied
    wav = project / 'backing.wav'
    run([commands['ffmpeg'], '-nostdin', '-n', '-i', str(source), '-map', '0:a:0', '-vn',
         '-af', 'aresample=48000:filter_size=64', '-c:a', 'pcm_f32le', str(wav)], log)
    report = json.loads(run([commands['ffprobe'], '-v', 'error', '-show_streams', '-show_format',
                             '-of', 'json', str(wav)], log))
    audio = report['streams'][0]
    if audio['codec_name'] != 'pcm_f32le' or audio['sample_rate'] != '48000':
        raise RuntimeError('El WAV generado no cumple el formato esperado.')
    (project / 'format.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    finish(project, name, args.profile, args.mic_input)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Preparación local de proyectos de bajo quinto.')
    sub = parser.add_subparsers(dest='command', required=True)
    new = sub.add_parser('new', help='Crear un proyecto nuevo en el directorio actual (PWD).')
    new.add_argument('source', help='URL autorizada o archivo de audio local.')
    new.add_argument('--name', required=True, help='Nombre de la carpeta nueva en PWD.')
    cookies = new.add_mutually_exclusive_group()
    cookies.add_argument('--cookies-from-browser', default='firefox', help='Navegador/perfil para yt-dlp (predeterminado: firefox).')
    cookies.add_argument('--no-cookies', action='store_const', const=None, dest='cookies_from_browser', help='Descargar sin cookies.')
    complete = sub.add_parser('finish', help='Crear sesión en una carpeta preparada, sin descargar de nuevo.')
    complete.add_argument('project', type=Path)
    for command in (new, complete):
        command.add_argument('--mic-input', metavar='PUERTO', help='Cambiar entrada compartida de Microfono, Voz y Voz_Segunda: configuración privada o Input 2 en ALSA por defecto.')
        command.add_argument('--profile', choices=('basic', 'professional', 'featured', 'integrated'), default='integrated', help='Balance inicial (predeterminado: integrated, aprobado con micrófono).')
    cal = sub.add_parser('calibration', help='ALSA: consultar ajustes guardados de Ardour; JACK: verificar perfil privado.')
    cal.add_argument('--apply', action='store_true', help='JACK explícito: reaplicar perfil; ALSA: rechazar sin cambios, calibrar en Ardour.')
    ex = sub.add_parser('export-wav', help='Cuantizar mezcla float/48 kHz a PCM con TPDF, sin sobrescribir.')
    ex.add_argument('source', type=Path)
    ex.add_argument('destination', type=Path)
    ex.add_argument('--start', type=float, required=True)
    ex.add_argument('--end', type=float, required=True)
    ex.add_argument('--bits', type=int, choices=(16,24), default=24)
    ex.add_argument('--gain-db', type=float, default=0)
    ex.add_argument('--json', action='store_true')
    diag = sub.add_parser('diagnose', help='Auditoría de solo lectura, informe privado nuevo.')
    diag.add_argument('--output', type=Path, required=True)
    val = sub.add_parser('validate', help='Medir audio sin modificarlo.')
    val.add_argument('audio', type=Path)
    val.add_argument('--json', action='store_true')
    val.add_argument('--music', nargs=2, type=float, metavar=('INICIO', 'FIN'))
    sy = sub.add_parser('sync', help='Diagnóstico con marcas manuales, sin corrección.')
    sy.add_argument('video', type=Path)
    sy.add_argument('audio', type=Path)
    sy.add_argument('--audio-marks', nargs=2, type=float, required=True)
    sy.add_argument('--video-marks', nargs=2, type=float, required=True)
    sy.add_argument('--uncertainty', type=float, default=0)
    sy.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.command == 'export-wav':
            from .export import export_wav
            from .analysis import display
            report = export_wav(args.source, args.destination, args.start, args.end, args.bits, args.gain_db)
            display(report, args.json)
            return report['exit_code']
        if args.command == 'diagnose':
            from .diagnose import diagnose
            diagnose(args.output)
            return 0
        if args.command in ('validate', 'sync'):
            from .analysis import validate, sync, display
            if args.command == 'validate':
                report = validate(args.audio, args.music)
            else:
                report = sync(args.video, args.audio, args.audio_marks, args.video_marks, args.uncertainty)
            display(report, args.json)
            return report.get('exit_code', 0)
        if args.command == 'calibration':
            from .calibration import calibration
            return 0 if calibration(apply=args.apply) else 1
        elif args.command == 'finish':
            finish(args.project, args.project.resolve().name, args.profile, args.mic_input)
        else:
            create(args)
    except (OSError, ValueError, RuntimeError, KeyError, ET.ParseError, subprocess.SubprocessError) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 1
    return 0
