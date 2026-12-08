import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src.calibration import calibration


class CalibrationTests(unittest.TestCase):
    def run_case(self, rate=48000, initial=0, prepare=False):
        metadata = {}
        self.value = initial
        self.writes = []
        def command(*args):
            if args[0] == 'pw-dump':
                return json.dumps([{'id': 42, 'type': ':Node', 'info': {'props': {'node.name': 'test'}}},
                                   {'type': ':Port', 'info': {'props': {'node.id': 42, 'port.alias': 'test:in'}}}])
            if args[0] == 'pw-metadata':
                if len(args) > 3:
                    metadata[args[4]] = args[5]
                    return ''
                return ''.join(f"key:'{k}' value:'{v}'\n" for k, v in metadata.items()) +  f"key:'clock.rate' value:'{rate}'\nkey:'clock.quantum' value:'256'"
            if args[1] == 'set-param':
                self.writes.append(args)
                self.value = 123
                return ''
            return f'ProcessLatency:quantum\n Float 0\nProcessLatency:rate\n Int {self.value}\nProcessLatency:ns\n Long 0'
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'routing.json'
            p.write_text(json.dumps({'backend':'JACK','instrument_input':'test:in','calibration':{
                'samples':123,'sample_rate':48000,'buffer_samples':256,
                'input_alias':'test:in','node_match':{'node.name':'test'}}}))
            with patch.dict(os.environ, STUDIO_ROUTING_CONFIG=str(p)), patch('src.calibration.command', side_effect=command):
                calibration(apply=True, prepare=prepare)
                calibration(apply=True, prepare=prepare)

    def test_apply_is_idempotent(self):
        self.run_case()
        self.assertEqual(len(self.writes), 1)

    def test_wrong_rate_does_not_write(self):
        with self.assertRaises(RuntimeError): self.run_case(rate=44100)
        self.assertFalse(self.writes)

    def test_other_compensation_not_overwritten(self):
        with self.assertRaises(RuntimeError): self.run_case(initial=321)
        self.assertFalse(self.writes)

    def test_prepare_restores_calibrated_engine(self):
        self.run_case(rate=44100, prepare=True)
        self.assertEqual(len(self.writes), 1)
