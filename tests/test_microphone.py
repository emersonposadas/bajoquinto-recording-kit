"""Micrófono predeterminado: captura independiente y aislamiento del flujo previo."""
import math
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from src.studio import main, configure_inputs
from src.routing import validate_microphone, microphone_port
from vocal_checks import assert_vocal_eq

CLI = Path(__file__).resolve().parents[1] / 'studio'

class MicrophoneTests(unittest.TestCase):
    def test_new_option(self):
        with patch('src.studio.create') as create:
            self.assertEqual(main(['new', 'fuente.wav', '--name', 'Prueba', '--mic-input', 'system:capture_2']), 0)
            self.assertEqual(create.call_args.args[0].mic_input, 'system:capture_2')

    def test_defaults_and_override(self):
        config = dict(backend='ALSA', instrument_input='system:capture_1')
        self.assertEqual(microphone_port(config), 'system:capture_2')
        config['microphone_input'] = 'system:capture_3'
        self.assertEqual(microphone_port(config), 'system:capture_3')
        self.assertEqual(microphone_port(config, 'system:capture_4'), 'system:capture_4')
        self.assertIsNone(microphone_port(dict(backend='JACK', instrument_input='test:in')))

    def test_invalid_ports(self):
        config = dict(backend='ALSA', instrument_input='system:capture_1')
        for port in ('', 'system:capture_1', 'jack:input_2'):
            with self.assertRaises(ValueError):
                validate_microphone(config, port)
        validate_microphone(config, None)
        validate_microphone(config, 'system:capture_2')

    def test_voice_shares_resolved_input(self):
        # Fixture de ruteo: verificar precedencia sin abrir hardware ni Ardour.
        cases = [
            (dict(backend='ALSA', device='USB test', instrument_input='system:capture_1',
                  master_outputs=['system:playback_1', 'system:playback_2'],
                  microphone_input='system:capture_3'), None, 'system:capture_3'),
            (dict(backend='JACK', instrument_input='test:instrument',
                  master_outputs=['test:l', 'test:r'], microphone_input='test:mic'),
             'test:override', 'test:override'),
            (dict(backend='JACK', instrument_input='test:instrument',
                  master_outputs=['test:l', 'test:r']), None, None),
        ]
        with tempfile.TemporaryDirectory() as d:
            for config, override, expected in cases:
                root = ET.Element('Session')
                routes = ET.SubElement(root, 'Routes')
                for name in ('Master', 'Cancion_Original', 'Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda'):
                    route = ET.SubElement(routes, 'Route', name=name)
                    for direction in ('Input', 'Output'):
                        io = ET.SubElement(route, 'IO', direction=direction)
                        count = 1 if direction == 'Input' and name in ('Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda') else 2
                        for index in range(count):
                            port = ET.SubElement(io, 'Port', name=f'{name}/{direction} {index}')
                            ET.SubElement(port, 'Connection', other='old:connection')
                session = Path(d)/'fixture.ardour'
                ET.ElementTree(root).write(session)
                with patch('src.routing.load_routing', return_value=config):
                    configure_inputs(session, override)
                tree = ET.parse(session)
                for name in ('Voz', 'Voz_Segunda', 'Microfono'):
                    ports = tree.findall(f"./Routes/Route[@name='{name}']/IO[@direction='Input']/Port")
                    self.assertEqual(len(ports), 1)
                    self.assertEqual([c.get('other') for c in ports[0]], [] if expected is None else [expected])

    def test_creation_profiles(self):
        with tempfile.TemporaryDirectory(prefix='micrófono ñ ') as d:
            root = Path(d)
            routing = root/'routing.json'
            routing.write_text(json.dumps(dict(backend='ALSA', device='USB test', instrument_input='system:capture_1', master_outputs=['system:playback_1','system:playback_2'])))
            config = root/'ardour-config.xml'
            config.write_text('<Ardour><AudioMIDISetup><EngineStates><State backend="ALSA" active="1" input-device="USB test" output-device="USB test" sample-rate="48000" buffer-size="256" n-periods="2" input-latency="23" output-latency="23"/></EngineStates></AudioMIDISetup></Ardour>')
            env = dict(os.environ, STUDIO_ROUTING_CONFIG=str(routing), STUDIO_ARDOUR_CONFIG=str(config))
            for profile in ('basic', 'professional', 'featured'):
                project = root/profile
                project.mkdir()
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=0.1','-ar','48000','-c:a','pcm_f32le',str(project/'backing.wav')], check=True)
                cmd = [str(CLI),'finish',str(project),'--profile',profile]
                result = subprocess.run(cmd,env=env,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                path = project/'session'/f'{profile}.ardour'
                tree = ET.parse(path)
                self.assertEqual(len(tree.findall('./Routes/Route')),6)
                mic = tree.find("./Routes/Route[@name='Microfono']")
                self.assertFalse(mic.findall("Processor[@type='lv2']"))
                self.assertEqual(mic.find(".//Controllable[@name='rec-enable']").get('value'), '0')
                self.assertEqual(mic.find(".//Controllable[@name='pan-azimuth']").get('value'),'0.5')
                self.assertEqual(mic.find("Processor[@type='amp']/Controllable").get('value'),'0')
                self.assertEqual(mic.find("Controllable[@name='monitor']").get('value'),'2')
                inputs = mic.findall("IO[@direction='Input']/Port")
                self.assertEqual(len(inputs),1)
                self.assertEqual(inputs[0].find('ExtConnection').get('other'),'system:capture_2')
                self.assertEqual(inputs[0].find('ExtConnection').get('for'),'ALSA;;USB test')
                self.assertEqual([p.find('Connection').get('other') for p in mic.findall("IO[@direction='Output']/Port")], ['Master/audio_in 1','Master/audio_in 2'])
                playlist = tree.find(f"./Playlists/Playlist[@id='{mic.get('audio-playlist')}']")
                self.assertFalse(playlist.findall('Region'))
                for voice_name in ('Voz', 'Voz_Segunda'):
                    voice = tree.find(f"./Routes/Route[@name='{voice_name}']")
                    assert_vocal_eq(self, voice, voice_name == 'Voz_Segunda')
                    self.assertEqual(voice.find(".//Controllable[@name='rec-enable']").get('value'), '0')
                    self.assertEqual(voice.find(".//Controllable[@name='pan-azimuth']").get('value'), '0.5')
                    self.assertAlmostEqual(20 * math.log10(float(voice.find("Processor[@type='amp']/Controllable").get('value'))), -12, places=5)
                    self.assertEqual(voice.find("Controllable[@name='monitor']").get('value'), '2')
                    self.assertEqual(len(voice.findall("IO[@direction='Input']/Port")), 1)
                    self.assertEqual(voice.find("IO[@direction='Input']/Port/ExtConnection").attrib,
                                     inputs[0].find('ExtConnection').attrib)
                    self.assertEqual([p.find('Connection').get('other') for p in voice.findall("IO[@direction='Output']/Port")], ['Master/audio_in 1', 'Master/audio_in 2'])
                    self.assertNotEqual(voice.get('audio-playlist'), mic.get('audio-playlist'))
                    self.assertFalse(tree.findall(f"./Playlists/Playlist[@id='{voice.get('audio-playlist')}']/Region"))
                self.assertNotEqual(tree.find("./Routes/Route[@name='Voz']").get('audio-playlist'),
                                    tree.find("./Routes/Route[@name='Voz_Segunda']").get('audio-playlist'))
                before = path.read_bytes()
                self.assertNotEqual(subprocess.run(cmd,env=env,capture_output=True).returncode,0)
                self.assertEqual(path.read_bytes(),before)
