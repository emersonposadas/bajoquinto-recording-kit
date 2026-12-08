import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from src.analysis import validate, sync
from src.studio import main


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='medición ñ ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def audio(self, codec='pcm_s24le', rate=48000, channels=2, signal='sine=frequency=997:duration=2'):
        p = self.root / 'audio ñ.wav'
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',signal,'-ar',str(rate),'-ac',str(channels),'-c:a',codec,str(p)], check=True)
        return p

    def test_formats_and_read_only(self):
        for codec in ('pcm_s16le','pcm_s24le','pcm_f32le'):
            for rate, channels in ((44100,1),(48000,2)):
                with self.subTest(codec=codec, rate=rate):
                    p=self.audio(codec,rate,channels); original=p.read_bytes()
                    r=validate(p, (0.2,1.8))
                    self.assertEqual(p.read_bytes(),original)
                    self.assertEqual((r['codec'],r['sample_rate'],r['channels']), (codec,rate,channels))
                    self.assertIsNotNone(r['metrics']['true_peak_dbtp'])
                    self.assertAlmostEqual(r['metrics']['sample_peak_dbfs'],(-18.06 if channels==1 else -21.07),delta=0.1)
                    self.assertIsNotNone(r['music']['lufs_i'])

    def test_float_over_and_silence(self):
        p=self.audio('pcm_f32le',channels=1,signal='aevalsrc=1.2*sin(2*PI*997*t):d=2')
        r=validate(p);self.assertGreater(r['metrics']['sample_peak_dbfs'],1)
        self.assertTrue(r['clipping_indication'])
        p=self.audio(signal='anullsrc=r=48000:cl=stereo:d=2')
        r=validate(p,(0,1));self.assertTrue(r['silence']);self.assertIsNone(r['metrics']['lufs_i'])
        self.assertIsNone(r['music']['lufs_i'])
        json.dumps(r,allow_nan=False)

    def test_errors(self):
        p=self.audio()
        for marks in ((1,0),(-1,1),(0,3),(0,float('nan'))):
            with self.assertRaises(ValueError):validate(p,marks)
        with patch('src.analysis.shutil.which', return_value=None):
            with self.assertRaises(RuntimeError):validate(p)
        p.write_text('invalid')
        self.assertEqual(main(['validate',str(p)]),1)

    def test_sync_fractional_and_signs(self):
        a=self.audio(signal='sine=duration=4')
        v=self.root/'video.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=16x16:r=30000/1001:d=4','-c:v','mpeg4',str(v)],check=True)
        original=v.read_bytes()
        for am,vm in [([0.3,3.3],[0.2,3.21]),([0.2,3.2],[0.3,3.29])]:
            r=sync(v,a,am,vm,0.01)
            self.assertAlmostEqual(r['offset_seconds'],am[0]-vm[0])
            self.assertAlmostEqual(r['drift_seconds'],(vm[1]-vm[0])-3)
            self.assertAlmostEqual(r['fps'],30000/1001)
            self.assertAlmostEqual(r['video_to_audio_intercept']+vm[1]*r['video_to_audio_scale'],am[1])
        self.assertEqual(original,v.read_bytes())
        for am in ([1,1],[2,1],[0,9],[0,float('nan')]):
            with self.assertRaises(ValueError):sync(v,a,am,[0,3])

    def test_export_tpdf_no_overwrite(self):
        from src.export import export_wav
        p=self.audio('pcm_f32le'); original=p.read_bytes()
        for bits in (16,24):
            target=self.root/f'mix{bits}.wav'
            r=export_wav(p,target,0,2,bits,-1)
            self.assertEqual(r['bits'],bits)
            self.assertAlmostEqual(r['duration_seconds'],2)
            self.assertAlmostEqual(r['metrics']['sample_peak_dbfs'],-22.07,delta=.1)
            with self.assertRaises(ValueError):export_wav(p,target,0,2,bits)
        self.assertEqual(original,p.read_bytes())

    def test_missing_metrics_and_fps(self):
        from types import SimpleNamespace
        p=self.audio()
        from src.analysis import probe
        data=probe(p)
        with patch('src.analysis.probe',return_value=data), patch('src.analysis.execute',return_value=SimpleNamespace(stderr='')):
            r=validate(p)
            self.assertEqual(len(r['unavailable']),4)
            self.assertEqual(r['exit_code'],2)
        video={'streams':[{'codec_type':'video','avg_frame_rate':'0/0'}],'format':{'duration':'5'}}
        with patch('src.analysis.probe',side_effect=[video,data]):
            with self.assertRaises(ValueError):sync('video',p,[0,1],[0,1])
