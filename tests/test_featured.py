from scene_checks import assert_mixer_scenes
"""El perfil aprobado conserva bypass interno y no hereda automatización/tomas."""
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

CLI = Path(__file__).resolve().parents[1] / 'studio'

class FeaturedTests(unittest.TestCase):
    def test_featured_new(self):
        with tempfile.TemporaryDirectory(prefix='destacado ñ ') as d:
            root = Path(d)
            routing = root/'routing.json'
            routing.write_text(json.dumps(dict(backend='JACK', instrument_input='test:in', master_outputs=['test:l','test:r'])))
            env = dict(os.environ, STUDIO_ROUTING_CONFIG=str(routing))
            source = root/'fuente.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=0.1','-ac','2',str(source)],check=True)
            result = subprocess.run([str(CLI),'new',str(source),'--name','Nuevo','--profile','featured'],cwd=root,env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            session = ET.parse(root/'Nuevo/session/Nuevo.ardour')
            routes = {r.get('name'):r for r in session.findall('./Routes/Route')}
            assert_mixer_scenes(self, session)
            song,inst,master = [routes[n] for n in ('Cancion_Original','Bajo_Quinto','Master')]
            def gain(route):return float(route.find("./Processor[@type='amp']/Controllable").get('value'))
            self.assertAlmostEqual(20*math.log10(gain(song)),-21.31886056,places=4)
            self.assertEqual(gain(inst),1)
            self.assertEqual(gain(master),1)
            processors = inst.findall("Processor[@type='lv2']")
            self.assertEqual([p.get('active') for p in processors],['1','1','1','1','0'])
            def ports(p):return {v.get('symbol'):float(v.get('value')) for v in p.findall('./lv2/Port')}
            self.assertEqual([ports(p)['enable'] for p in processors[:4]],[0,0,1,1])
            self.assertEqual(ports(processors[3])['thr'],0)
            self.assertTrue(all(a.get('state')=='Off' for a in processors[3].findall('.//AutomationList')))
            self.assertFalse(any((e.text or '').strip() for e in processors[3].findall('.//events')))
            self.assertEqual(song.find("Processor[@type='lv2']").get('active'),'0')
            limiter=master.find("Processor[@type='lv2']")
            self.assertEqual(limiter.get('active'),'1')
            self.assertAlmostEqual(20*math.log10(ports(limiter)['g_in']),10,places=3)
            self.assertEqual(ports(limiter)['ovs'],22)
            self.assertEqual(ports(limiter)['dith'],0)
            playlist=session.find("./Playlists/Playlist[@id='"+inst.get('audio-playlist')+"']")
            self.assertFalse(playlist.findall('Region'))
            region=session.find("./Playlists/Playlist[@id='"+song.get('audio-playlist')+"']/Region")
            self.assertTrue(region.get('length').endswith('@a1411200000'))
            readme=(root/'Nuevo/LEEME.txt').read_text()
            self.assertIn('−21,32',readme)
            self.assertNotIn('−12,10',readme)
