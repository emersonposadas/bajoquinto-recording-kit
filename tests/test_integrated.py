from scene_checks import assert_mixer_scenes
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from vocal_checks import assert_vocal_eq

CLI = Path(__file__).resolve().parents[1] / 'studio'

class IntegratedTests(unittest.TestCase):
    def test_default_new(self):
        with tempfile.TemporaryDirectory(prefix='integrado ñ ') as d:
            root = Path(d)
            routing = root/'routing.json'
            routing.write_text(json.dumps(dict(backend='JACK', instrument_input='test:in', microphone_input='test:mic', master_outputs=['test:l','test:r'])))
            env = dict(os.environ, STUDIO_ROUTING_CONFIG=str(routing))
            source = root/'fuente.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=0.1','-ac','2',str(source)],check=True)
            p = subprocess.run([str(CLI),'new',str(source),'--name','Nuevo'],cwd=root,env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            tree = ET.parse(root/'Nuevo/session/Nuevo.ardour')
            routes = {r.get('name'):r for r in tree.findall('./Routes/Route')}
            assert_mixer_scenes(self, tree)
            def gain(name, kind='amp'):
                return float(routes[name].find(f"Processor[@type='{kind}']/Controllable").get('value'))
            self.assertAlmostEqual(gain('Cancion_Original'),0.024083376568385072,places=7)
            self.assertAlmostEqual(20*math.log10(gain('Microfono')),-3,places=5)
            self.assertAlmostEqual(20*math.log10(gain('Master','trim')),11,places=5)
            self.assertAlmostEqual(20*math.log10(gain('Voz')),-12,places=5)
            self.assertEqual(routes['Voz'].find(".//Controllable[@name='rec-enable']").get('value'),'0')
            self.assertEqual(routes['Voz'].find("IO[@direction='Input']/Port/ExtConnection").get('other'),'test:mic')
            assert_vocal_eq(self, routes['Voz'], False)
            self.assertEqual(len(routes), 6)
            self.assertAlmostEqual(20*math.log10(gain('Voz_Segunda')),-12,places=5)
            second = routes['Voz_Segunda']
            self.assertEqual(second.find(".//Controllable[@name='rec-enable']").get('value'),'0')
            self.assertEqual(second.find("Controllable[@name='monitor']").get('value'),'2')
            self.assertEqual(second.find(".//Controllable[@name='pan-azimuth']").get('value'),'0.5')
            self.assertEqual(second.find("IO[@direction='Input']/Port/ExtConnection").get('other'),'test:mic')
            assert_vocal_eq(self, second, True)
            self.assertNotEqual(second.get('audio-playlist'), routes['Voz'].get('audio-playlist'))
            self.assertEqual(gain('Master'),1)
            self.assertEqual(gain('Bajo_Quinto'),1)
            self.assertFalse(routes['Master'].findall("Processor[@type='lv2']"))
            self.assertFalse(routes['Microfono'].findall("Processor[@type='lv2']"))
            self.assertEqual(routes['Microfono'].find(".//Controllable[@name='rec-enable']").get('value'),'0')
            self.assertEqual(len(routes['Bajo_Quinto'].findall("Processor[@type='lv2']")),1)
            for name in ('Bajo_Quinto','Microfono','Voz','Voz_Segunda'):
                self.assertFalse(tree.findall(f"./Playlists/Playlist[@id='{routes[name].get('audio-playlist')}']/Region"))
            region = tree.find(f"./Playlists/Playlist[@id='{routes['Cancion_Original'].get('audio-playlist')}']/Region")
            self.assertTrue(region.get('length').endswith('@a1411200000'))
            self.assertIn('No volver a sumar +11 dB', (root/'Nuevo/LEEME.txt').read_text())
            # Recargar realmente las escenas: incluye Trim, silencios y retorno.
            check = root/'comprobar escenas.lua'
            check.write_text('''
local s = load_session(arg[1], arg[2]); assert(s)
local disp = PBD.GroupControlDisposition.NoGroup
local song = s:route_by_name('Cancion_Original'):gain_control()
local trim = s:route_by_name('Master'):trim_control()
song:set_value(0.5, disp); trim:set_value(1, disp)
ARDOUR.LuaAPI.usleep(200000)
s:store_nth_mixer_scene(0)
s:nth_mixer_scene(0, false):set_name('GRABAR')
s:apply_nth_mixer_scene(1)
ARDOUR.LuaAPI.usleep(200000)
assert(math.abs(song:get_value()-0.024083376568385072)<0.00001)
assert(math.abs(trim:get_value()-10^(11/20))<0.00001)
assert(s:route_by_name('Voz'):mute_control():get_value()==1)
assert(s:route_by_name('Voz_Segunda'):mute_control():get_value()==1)
s:apply_nth_mixer_scene(0)
ARDOUR.LuaAPI.usleep(200000)
assert(math.abs(song:get_value()-0.5)<0.00001)
assert(math.abs(trim:get_value()-1)<0.00001)
assert(s:route_by_name('Voz'):mute_control():get_value()==0)
print('RECALL_OK')
close_session(); quit()
''')
            session_dir = root/'Nuevo/session'
            session_file = session_dir/'Nuevo.ardour'
            original = session_file.read_bytes()
            result = subprocess.run(['ardour9-lua', str(check), str(session_dir), 'Nuevo'],
                                    env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('RECALL_OK', result.stdout)
            self.assertEqual(session_file.read_bytes(), original)
            # Segunda ejecución rechazada, sin pisar escenas ni el archivo.
            result = subprocess.run(['ardour9-lua', str(CLI.parent/'src/mixer_scenes.lua'),
                                     str(session_dir), 'Nuevo', 'current'],
                                    env=env, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('STUDIO_SCENES_OK', result.stdout)
            self.assertEqual(session_file.read_bytes(), original)
