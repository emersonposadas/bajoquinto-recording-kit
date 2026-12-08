import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src.calibration import calibration, prepare_recording
from src.routing import load_routing


class AlsaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='alsa ñ ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config = self.root / 'routing.json'
        self.ardour = self.root / 'config'
        self.routing = dict(backend='ALSA', device='USB test', instrument_input='system:capture_1', master_outputs=['system:playback_1', 'system:playback_2'])
        self.config.write_text(json.dumps(self.routing))
        self.state = '<Ardour><AudioMIDISetup><EngineStates><State backend="ALSA" active="1" input-device="USB test" output-device="USB test" sample-rate="48000" buffer-size="1024" n-periods="2" input-latency="23" output-latency="23"/></EngineStates></AudioMIDISetup></Ardour>'
        self.ardour.write_text(self.state)
        env = patch.dict(os.environ, STUDIO_ROUTING_CONFIG=str(self.config), STUDIO_ARDOUR_CONFIG=str(self.ardour))
        env.start()
        self.addCleanup(env.stop)

    def test_alsa_never_calls_pipewire_or_writes_preferences(self):
        before = self.ardour.read_bytes()
        with patch('src.calibration.command', side_effect=AssertionError('No llamar PipeWire')):
            self.assertTrue(calibration())
            with self.assertRaises(RuntimeError):
                calibration(apply=True)
            self.assertTrue(prepare_recording())
        self.assertEqual(self.ardour.read_bytes(), before)

    def test_incompatible_saved_engine_fails_without_writes(self):
        for old, new in [('48000', '44100'), ('backend="ALSA"', 'backend="JACK/Pipewire"'), ('output-device="USB test"', 'output-device="Laptop"'), ('active="1"', 'active="0"'), ('buffer-size="1024"', 'buffer-size="0"')]:
            with self.subTest(new=new):
                self.ardour.write_text(self.state.replace(old, new))
                before = self.ardour.read_bytes()
                with self.assertRaises((RuntimeError, ValueError)):
                    prepare_recording()
                self.assertEqual(self.ardour.read_bytes(), before)

    def test_rejects_mixed_backends_and_invalid_routes(self):
        for change in [dict(calibration={'samples':637}), dict(instrument_input='pw:alias'), dict(master_outputs=['system:playback_1'] * 2), dict(device=''), dict(backend='unknown')]:
            with self.subTest(change=change):
                self.config.write_text(json.dumps(dict(self.routing, **change)))
                with self.assertRaises(ValueError):
                    load_routing()

    def test_unknown_backend_and_error_paths_never_call_pipewire(self):
        with patch('src.calibration.command', side_effect=AssertionError('No llamar PipeWire')):
            for backend in (None, '', 'unknown'):
                self.config.write_text(json.dumps(dict(self.routing, backend=backend)))
                with self.assertRaises(ValueError):calibration(apply=True)
            self.config.write_text(json.dumps(self.routing))
            self.ardour.write_text('<invalid')
            import xml.etree.ElementTree as ET
            with self.assertRaises(ET.ParseError):calibration(apply=True)
