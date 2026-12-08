"""Reaplicación explícita de una calibración local previamente medida."""
import json
import os
from pathlib import Path
import re
import subprocess


def command(*args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=10)
    if p.returncode:
        raise RuntimeError(f'{args[0]} falló: {p.stderr.strip()}')
    return p.stdout


def pipewire_calibration(apply=False, prepare=False):
    routing = Path(os.environ.get('STUDIO_ROUTING_CONFIG', str(Path(__file__).resolve().parents[1] / 'config/routing.json')))
    config = json.loads(routing.read_text())
    c = config.get('calibration')
    if not c:
        raise RuntimeError('No hay calibración medida en la configuración privada.')
    samples = c['samples']
    if type(samples) is not int or not 0 <= samples <= 48000:
        raise ValueError('Compensación inválida: se requieren muestras enteras entre 0 y 48000.')
    if config['instrument_input'] != c['input_alias']:
        raise RuntimeError('La entrada configurada no coincide con la calibrada.')
    objects = json.loads(command('pw-dump'))
    matches = [o for o in objects if o.get('type', '').endswith(':Node') and
               all(o.get('info', {}).get('props', {}).get(k) == v for k, v in c['node_match'].items())]
    if len(matches) != 1:
        raise RuntimeError('No se encontró una única interfaz coincidente con la calibrada.')
    node = str(matches[0]['id'])
    ports = [o for o in objects if o.get('type', '').endswith(':Port') and
             str(o.get('info', {}).get('props', {}).get('node.id')) == node and
             o.get('info', {}).get('props', {}).get('port.alias') == c['input_alias']]
    if len(ports) != 1:
        raise RuntimeError('El puerto calibrado no pertenece a la interfaz esperada.')
    metadata = command('pw-metadata', '-n', 'settings')
    def setting(key):
        match = re.search(r"key:'" + re.escape(key) + r"' value:'(\d+)'", metadata)
        return int(match[1]) if match else 0
    def current():
        raw = command('pw-cli', 'enum-params', node, 'ProcessLatency')
        values = []
        for key, typ in [('quantum', 'Float'), ('rate', 'Int'), ('ns', 'Long')]:
            m = re.search(r'ProcessLatency:' + key + r'.*?\n\s*' + typ + r' ([\d.eE+\-]+)', raw)
            if not m:
                raise RuntimeError('No se pudo interpretar ProcessLatency.')
            values.append(float(m[1]))
        return values
    before = current()
    if before[0] != 0 or before[2] != 0 or before[1] not in (0, samples):
        raise RuntimeError('Existe otra compensación; revisar antes de reemplazarla.')
    changes = []
    latency_attempted = False
    try:
        for key, expected in [('rate', c['sample_rate']), ('quantum', c['buffer_samples'])]:
            if type(expected) is not int or expected <= 0:
                raise ValueError('Frecuencia o buffer inválido.')
            actual = setting('clock.force-' + key) or setting('clock.' + key)
            if actual != expected and not prepare:
                raise RuntimeError(f'{key} no coincide con la calibración; no se modificó el motor.')
            if prepare and setting('clock.force-' + key) != expected:
                prop = 'clock.force-' + key
                changes.append((prop, setting(prop)))
                command('pw-metadata', '-n', 'settings', '0', prop, str(expected))
        if changes:
            verified = command('pw-metadata', '-n', 'settings')
            for key, expected in [('rate', c['sample_rate']), ('quantum', c['buffer_samples'])]:
                if not re.search(r"key:'clock.force-" + key + r"' value:'" + str(expected) + "'", verified):
                    raise RuntimeError('El motor no aceptó la configuración calibrada.')
        if apply and before[1] != samples:
            latency_attempted = True
            command('pw-cli', 'set-param', node, 'ProcessLatency', f'{{ quantum = 0 rate = {samples} ns = 0 }}')
        after = current()
        active = after == [0, samples, 0]
        if apply and not active:
            raise RuntimeError('No se pudo verificar la compensación aplicada.')
    except Exception:
        if latency_attempted:
            command('pw-cli', 'set-param', node, 'ProcessLatency', f'{{ quantum = 0 rate = {int(before[1])} ns = 0 }}')
        for prop, old in reversed(changes):
            command('pw-metadata', '-n', 'settings', '0', prop, str(old))
        raise
    print(f'Calibración guardada: {samples} muestras; {c["sample_rate"]} Hz; buffer {c["buffer_samples"]}.')
    print('Compensación activa y verificada.' if active else 'Compensación inactiva. Ejecuta studio calibration --apply antes de grabar.')
    return active


def alsa_settings(config):
    """Leer ajustes persistidos; no afirmar estado del motor ni una nueva medición."""
    import xml.etree.ElementTree as ET
    base = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
    path = Path(os.environ.get('STUDIO_ARDOUR_CONFIG', str(base / 'ardour9/config')))
    states = ET.parse(path).findall('.//AudioMIDISetup/EngineStates/State')
    matches = [s for s in states if s.get('active') == '1' and s.get('backend') == 'ALSA'
               and s.get('input-device') == config['device'] and s.get('output-device') == config['device']]
    if len(matches) != 1:
        raise RuntimeError('Selecciona ALSA y la misma interfaz configurada como entrada y salida en Ardour; guarda y cierra Ardour.')
    state = matches[0]
    for key in ('sample-rate', 'buffer-size', 'n-periods', 'input-latency', 'output-latency'):
        try:
            value = int(state.get(key, ''))
        except ValueError:
            raise ValueError('Ajuste ALSA ausente o inválido: ' + key) from None
        if value < 0 or (key in ('sample-rate', 'buffer-size', 'n-periods') and value == 0):
            raise ValueError('Ajuste ALSA inválido: ' + key)
    if state.get('sample-rate') != '48000':
        raise RuntimeError('La creación de sesiones requiere ALSA a 48000 Hz; ajusta Ardour antes de continuar.')
    print('ALSA: configuración guardada de entrada/salida coincidente; 48000 Hz; buffer ' + state.get('buffer-size') + '.')
    print('Latencias guardadas (muestras): entrada ' + state.get('input-latency') + ', salida ' + state.get('output-latency') + '.')
    print('Solo lectura: no se verificó el motor activo ni se midió latencia. Calibra en Ardour con cable de retorno y verifica una toma.')
    return True


def calibration(apply=False, prepare=False):
    # Un perfil legacy se conserva, pero exige selección explícita de backend.
    routing = Path(os.environ.get('STUDIO_ROUTING_CONFIG', str(Path(__file__).resolve().parents[1] / 'config/routing.json')))
    config = json.loads(routing.read_text())
    if config.get('backend') == 'ALSA':
        from .routing import load_routing
        result = alsa_settings(load_routing())
        if apply:
            raise RuntimeError('ALSA: --apply no está soportado; calibrar en Ardour. No se modificó nada.')
        return result
    if config.get('backend') != 'JACK':
        raise ValueError('Backend de calibración no soportado.')
    return pipewire_calibration(apply=apply, prepare=prepare)


def prepare_recording():
    """ALSA conserva ajustes de Ardour; JACK admite el perfil heredado explícito."""
    from .routing import load_routing
    config = load_routing()
    if config['backend'] == 'ALSA':
        return alsa_settings(config)
    if config.get('calibration'):
        if not calibration(apply=False, prepare=False):
            raise RuntimeError('La calibración no está activa.')
    else:
        print('Sin perfil local de calibración: sesión preparada sin compensación verificada.')
