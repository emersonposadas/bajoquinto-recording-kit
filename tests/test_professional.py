from scene_checks import assert_mixer_scenes
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from src.analysis import validate

CLI = Path(__file__).resolve().parents[1]/'studio'

class ProfessionalTests(unittest.TestCase):
    def test_new_and_real_export(self):
        with tempfile.TemporaryDirectory(prefix='profesional ñ ') as d:
            root=Path(d)
            routing=root/'routing.json'
            routing.write_text(json.dumps(dict(backend='JACK',instrument_input='test:in',master_outputs=['test:l','test:r'])))
            env=dict(os.environ,STUDIO_ROUTING_CONFIG=str(routing))
            source=root/'source.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=997:duration=2','-ac','2',str(source)],check=True)
            p=subprocess.run([str(CLI),'new',str(source),'--name','Prueba','--profile','professional'],cwd=root,env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr + (root/'Prueba/preparation.log').read_text()[-3000:])
            session=root/'Prueba/session'
            tree=ET.parse(session/'Prueba.ardour')
            assert_mixer_scenes(self, tree)
            def plugins(name):return tree.findall(f"./Routes/Route[@name='{name}']/Processor[@type='lv2']")
            instrument=plugins('Bajo_Quinto')
            self.assertEqual(len(instrument),5)
            self.assertEqual([x.get('active') for x in instrument],['1','0','0','0','0'])
            comp=instrument[3]
            ports={p.get('symbol'):float(p.get('value')) for p in comp.findall('./lv2/Port')}
            self.assertEqual([ports[k] for k in ('att','rel','rat','kn')],[25,100,2,4])
            reverb=instrument[-1]
            rp={p.get('symbol'):float(p.get('value')) for p in reverb.findall('./lv2/Port')}
            self.assertAlmostEqual(rp['decay'],0.7,places=5)
            self.assertEqual(rp['predelay'],15)
            self.assertEqual(len(tree.findall("./Routes/Route[@name='Bajo_Quinto']/IO[@direction='Input']/Port")),1)
            self.assertEqual(len(tree.findall("./Routes/Route[@name='Bajo_Quinto']/IO[@direction='Output']/Port")),2)
            limiter=plugins('Master')[0]
            ports={p.get('symbol'):float(p.get('value')) for p in limiter.findall('./lv2/Port')}
            self.assertEqual(ports['ovs'],22)
            self.assertEqual(ports['boost'],0)
            self.assertAlmostEqual(ports['th'],10**(-1/20),places=5)
            self.assertEqual(limiter.get('active'),'0')
            self.assertEqual(plugins('Cancion_Original')[0].get('active'),'0')
            before=(session/'Prueba.ardour').read_bytes()
            for depth in (24,16):
                output=root/f'mix{depth}.wav'
                p=subprocess.run(['ardour9-export','-b',str(depth),'-s','48000','-o',str(output),str(session),'Prueba'],env=env,capture_output=True,text=True)
                self.assertEqual(p.returncode,0,p.stderr)
                self.assertTrue(output.is_file(),p.stdout+p.stderr)
                r=validate(output)
                self.assertEqual(r['bits'],depth)
                self.assertEqual(r['channels'],2)
                self.assertAlmostEqual(r['duration_seconds'],7,places=3)
            self.assertEqual(before,(session/'Prueba.ardour').read_bytes())

            script=root/'activate.lua'
            script.write_text("""local s=load_session(arg[1],arg[2])
local p=s:route_by_name('Master'):nth_plugin(0)
assert(ARDOUR.LuaAPI.set_processor_param(p,5,50))
p:activate()
s:save_state('')
close_session()
quit()
""")
            subprocess.run(['ardour9-lua',str(script),str(session),'Prueba'],env=env,capture_output=True,check=True)
            output=root/'limited.wav'
            subprocess.run(['ardour9-export','-b','float','-s','48000','-o',str(output),str(session),'Prueba'],env=env,capture_output=True,check=True)
            r=validate(output)
            self.assertLessEqual(r['metrics']['true_peak_dbtp'],-0.9)
            self.assertGreater(r['metrics']['true_peak_dbtp'],-2)
            self.assertAlmostEqual(r['duration_seconds'],7,places=3)
