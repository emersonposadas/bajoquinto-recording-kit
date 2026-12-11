"""Configuration de puertos; nombres físicos verificados fuera de la plantilla."""
import json
import os
from pathlib import Path
import re


def load_routing():
    path = Path(os.environ.get('STUDIO_ROUTING_CONFIG', str(Path(__file__).resolve().parents[1] / 'config/routing.json')))
    config = json.loads(path.read_text(encoding='utf-8'))
    backend = config.get('backend')
    ports = [config.get('instrument_input')] + config.get('master_outputs', []) if isinstance(config.get('master_outputs'), list) else []
    if backend not in ('ALSA', 'JACK') or len(ports) != 3 or any(not isinstance(p, str) or not p.strip() for p in ports) or ports[1] == ports[2]:
        raise ValueError('Configuración de backend, entrada mono o salidas L/R inválida.')
    if backend == 'ALSA':
        device = config.get('device')
        if not isinstance(device, str) or not device.strip() or ';' in device:
            raise ValueError('ALSA requiere el nombre exacto de la misma interfaz de entrada y salida.')
        if not re.fullmatch(r'system:capture_[1-9][0-9]*', ports[0]) or any(not re.fullmatch(r'system:playback_[1-9][0-9]*', p) for p in ports[1:]):
            raise ValueError('ALSA requiere puertos system:capture_N y system:playback_N verificados en Ardour.')
        if config.get('calibration'):
            raise ValueError('Retira el perfil antiguo de PipeWire de la configuración ALSA; no se trasladan offsets.')
    return config


def connection_backend(config):
    # Formato observado en una sesión XML 7003 guardada por Ardour 9 con ALSA.
    return 'ALSA;;' + config['device'] if config['backend'] == 'ALSA' else 'JACK'


def validate_microphone(config, port):
    """Puerto explícito: no deducir Input 2 a partir de nombres de otro backend."""
    if port is None:
        return
    if not isinstance(port, str) or not port.strip() or port == config['instrument_input']:
        raise ValueError('El micrófono requiere un puerto distinto del instrumento.')
    if config['backend'] == 'ALSA' and not re.fullmatch(r'system:capture_[1-9][0-9]*', port):
        raise ValueError('Micrófono ALSA: especifica el puerto system:capture_N comprobado en Ardour.')


def microphone_port(config, override=None):
    """ALSA: Input 2 solicitado; JACK requiere un nombre explícito del backend."""
    port = override if override is not None else config.get('microphone_input')
    if port is None and config['backend'] == 'ALSA':
        port = 'system:capture_2'
    validate_microphone(config, port)
    return port
