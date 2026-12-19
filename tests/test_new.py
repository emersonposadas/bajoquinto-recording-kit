from scene_checks import assert_mixer_scenes
import os
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from src.studio import main

CLI = Path(__file__).resolve().parents[1] / 'studio'

class NewTests(unittest.TestCase):
    def test_audio_and_pwd(self):
        with tempfile.TemporaryDirectory(prefix='bajo quinto ñ ') as tmp:
            root = Path(tmp)
            routing = root / 'routing.json'
            routing.write_text(json.dumps({'backend': 'JACK', 'instrument_input': 'test-device:input', 'master_outputs': ['test-device:left', 'test-device:right']}))
            env = dict(os.environ, STUDIO_ROUTING_CONFIG=str(routing))
            for channels, rate in [(1, 44100), (2, 48000)]:
                backend_key = 'JACK'
                input_port = 'test-device:input'
                output_ports = ['test-device:left', 'test-device:right']
                if channels == 2:
                    backend_key = 'ALSA;;USB test'
                    input_port = 'system:capture_1'
                    output_ports = ['system:playback_1', 'system:playback_2']
                    routing.write_text(json.dumps(dict(backend='ALSA', device='USB test', instrument_input=input_port, master_outputs=output_ports)))
                    ardour_config = root / 'ardour-config.xml'
                    ardour_config.write_text('<Ardour><AudioMIDISetup><EngineStates><State backend="ALSA" active="1" input-device="USB test" output-device="USB test" sample-rate="48000" buffer-size="1024" n-periods="2" input-latency="23" output-latency="23"/></EngineStates></AudioMIDISetup></Ardour>')
                    env['STUDIO_ARDOUR_CONFIG'] = str(ardour_config)
                source = root / f'original {channels}.wav'
                subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                                'sine=frequency=440:duration=0.1', '-ac', str(channels),
                                '-ar', str(rate), str(source)], check=True)
                original = source.read_bytes()
                name = f'Proyecto ñ {channels}'
                command = [str(CLI), 'new', str(source), '--name', name, '--profile', 'basic']
                result = subprocess.run(command, cwd=root, capture_output=True, text=True, env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((root/name/'session'/(name + '.ardour')).is_file())
                session_dir = root/name/'session'
                self.assertTrue((session_dir/'export').is_dir())
                self.assertFalse((session_dir/'export').is_symlink())
                self.assertFalse((session_dir/'exports').exists())
                session = ET.parse(root/name/'session'/(name + '.ardour')).getroot()
                assert_mixer_scenes(self, session)
                route = session.find("./Routes/Route[@name='Cancion_Original']")
                playlist = session.find("./Playlists/Playlist[@id='" + route.get('audio-playlist') + "']")
                self.assertFalse(route.findall("./IO[@direction='Input']/Port/ExtConnection"))
                instrument = session.find("./Routes/Route[@name='Bajo_Quinto']/IO[@direction='Input']")
                monitor = session.find("./Routes/Route[@name='Bajo_Quinto']/Controllable[@name='monitor']")
                self.assertIn('MonitorDisk', monitor.get('monitoring', '').split(','))
                self.assertEqual(monitor.get('value'), '2', monitor.attrib)
                connections = instrument.findall('./Port/ExtConnection')
                self.assertEqual(len(connections), 1)
                self.assertEqual(connections[0].get('other'),
                                 input_port)
                self.assertEqual(connections[0].get('for'), backend_key)
                self.assertEqual(len(session.findall('./Routes/Route')), 6)
                mic = session.find("./Routes/Route[@name='Microfono']")
                self.assertIsNotNone(mic)
                mic_connections = mic.findall("./IO[@direction='Input']/Port/ExtConnection")
                self.assertEqual([c.get('other') for c in mic_connections], ['system:capture_2'] if channels == 2 else [])
                voice_connections = session.findall("./Routes/Route[@name='Voz']/IO[@direction='Input']/Port/ExtConnection")
                self.assertEqual([c.attrib for c in voice_connections], [c.attrib for c in mic_connections])
                instrument_playlist = session.find("./Playlists/Playlist[@id='" + session.find("./Routes/Route[@name='Bajo_Quinto']").get('audio-playlist') + "']")
                self.assertFalse(instrument_playlist.findall('Region'))
                master_ports = session.findall("./Routes/Route[@name='Master']/IO[@direction='Output']/Port")
                self.assertEqual([[c.get('other') for c in port] for port in master_ports],
                                 [[p] for p in output_ports])
                self.assertTrue(all(c.get('for') == backend_key for port in master_ports for c in port))
                if channels == 2:
                    self.assertEqual(session.find('EngineHints').get('backend'), 'ALSA')
                    self.assertEqual(session.find('EngineState/PortEngine').get('input-device'), 'USB test')
                    self.assertTrue(all(c.get('for') == backend_key for c in session.findall('./Click/IO/Port/ExtConnection')))
                for track_name in ('Cancion_Original', 'Bajo_Quinto', 'Microfono', 'Voz', 'Voz_Segunda'):
                    ports = session.findall(f"./Routes/Route[@name='{track_name}']/IO[@direction='Output']/Port")
                    self.assertEqual([[c.get('other') for c in port] for port in ports],
                                     [['Master/audio_in 1'], ['Master/audio_in 2']])
                regions = playlist.findall('Region')
                self.assertEqual(len(regions), 1)
                region = regions[0]
                self.assertEqual(region.get('channels'), str(channels))
                # Superclock serializado y comprobado por Ardour 9: 282240000 ticks/s.
                self.assertEqual(region.get('length'), 'a28224000@a1411200000')
                self.assertEqual(region.get('start'), 'a0')
                gain = route.find("./Processor[@type='amp']/Controllable").get('value')
                self.assertAlmostEqual(20 * math.log10(float(gain)), -12.101290773090884, places=4)
                self.assertFalse(route.findall("./Processor[@type='lv2']"))
                instrument_route = session.find("./Routes/Route[@name='Bajo_Quinto']")
                eq = instrument_route.find("./Processor[@unique-id='urn:ardour:a-eq']")
                self.assertIsNotNone(eq)
                self.assertEqual(eq.get('active'), '1')
                expected_eq = dict(zip(
                    ['freql','gl','freq1','g1','bw1','freq2','g2','bw2','freq3','g3','bw3',
                     'freq4','g4','bw4','freqh','gh','master','filtogl','filtog1','filtog2',
                     'filtog3','filtog4','filtogh','enable'],
                    [70,-2,300,-1.5,1.2,1000,0,1,1800,1.5,1.2,6000,0,1,7500,-1,-1,1,1,1,1,1,1,1]))
                actual_eq = {e.get('symbol'): float(e.get('value')) for e in eq.findall('./lv2/Port')}
                self.assertEqual(set(actual_eq), set(expected_eq))
                for symbol, value in expected_eq.items():
                    self.assertAlmostEqual(actual_eq[symbol], value, places=5)
                processors = instrument_route.findall('Processor')
                amp = instrument_route.find("./Processor[@type='amp']")
                self.assertLess(processors.index(eq), processors.index(amp))

                media = list((root/name/'session'/'interchange').glob('*/audiofiles/studio_backing.wav'))
                self.assertEqual(len(media), 1)
                self.assertEqual(media[0].read_bytes(), (root/name/'backing.wav').read_bytes())
                for port in route.findall("./IO[@direction='Output']/Port"):
                    self.assertTrue(port.find('Connection').get('other').startswith('Master/'))
                report = json.loads((root/name/'format.json').read_text())
                self.assertEqual(report['streams'][0]['channels'], channels)
                self.assertEqual(report['streams'][0]['sample_rate'], '48000')
                self.assertEqual(report['streams'][0]['codec_name'], 'pcm_f32le')
                self.assertEqual(source.read_bytes(), original)
                self.assertNotEqual(subprocess.run(command, cwd=root, capture_output=True).returncode, 0)

    def test_cookie_options(self):
        for options, expected in [([], 'firefox'), (['--no-cookies'], None),
                                  (['--cookies-from-browser', 'firefox:perfil'], 'firefox:perfil')]:
            with patch('src.studio.create') as create:
                self.assertEqual(main(['new', 'https://example.invalid/media', '--name', 'Prueba'] + options), 0)
                self.assertEqual(create.call_args.args[0].cookies_from_browser, expected)

if __name__ == '__main__':
    unittest.main()
