"""Auditoría de solo lectura; informe privado solicitado explícitamente."""
import glob
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import xml.etree.ElementTree as ET


def diagnose(output):
    report = {'commands': {}, 'files': {}, 'limitations': [
        'Ajustes guardados no equivalen a motor activo; no se abren dispositivos.',
        'Sin prueba física: calibración, XRUNs y puertos efectivos no certificados.']}
    for cmd in [('uname','-a'), ('lscpu',), ('free','-h'), ('aplay','-l'), ('arecord','-l'),
                ('pgrep','-a','ardour'), ('ardour9-lua','-V'), ('ardour9-export','--help'),
                ('ffmpeg','-version'), ('yt-dlp','--version')]:
        if shutil.which(cmd[0]):
            try:
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                report['commands'][' '.join(cmd)] = dict(code=p.returncode, output=p.stdout+p.stderr)
            except subprocess.TimeoutExpired:
                report['commands'][' '.join(cmd)] = {'error':'Tiempo agotado'}
        else:
            report['commands'][cmd[0]] = {'error':'No disponible'}
    for pattern in ('/proc/asound/cards', '/proc/asound/card*/pcm*/sub*/hw_params', '/proc/asound/card*/stream*'):
        for f in glob.glob(pattern):
            try:
                report['files'][f] = Path(f).read_text()
            except OSError:
                report['files'][f] = 'No legible'
    base = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home()/'.config')))
    conf = Path(os.environ.get('STUDIO_ARDOUR_CONFIG', str(base/'ardour9/config')))
    if conf.exists():
        report['saved_engine_states'] = [s.attrib for s in ET.parse(conf).findall('.//AudioMIDISetup/EngineStates/State')]
    report['config_locations'] = [str(p) for p in base.glob('ardour*')]
    report['lv2_manifests'] = [str(p) for root in (Path('/usr/lib/lv2'), Path.home()/'.lv2') for p in root.glob('*/manifest.ttl')]
    report['templates_exports'] = [str(p) for root in (base/'ardour9', Path('/usr/share/ardour9')) for p in root.glob('**/*.format')]
    report['rtprio_limits'] = resource.getrlimit(resource.RLIMIT_RTPRIO)
    report['memlock_limits'] = resource.getrlimit(resource.RLIMIT_MEMLOCK)
    report['free_bytes'] = shutil.disk_usage('.').free
    # Exclusivo: nunca sustituir un informe previo ni una ruta elegida por error.
    with Path(output).open('x', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('Auditoría guardada localmente. Contiene datos privados: no versionar ni compartir sin revisar.')
