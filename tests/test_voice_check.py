import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'app'))
from voice_check import check
from supervisor import voice_preflight,failure_action

class VoiceCheckTests(unittest.TestCase):
    def test_missing_numpy(self):
        def load(name):
            if name=='numpy':raise ModuleNotFoundError('No module named numpy')
        with tempfile.TemporaryDirectory() as tmp,patch('voice_check.importlib.import_module',side_effect=load):
            errors=check(tmp,models=False)
            self.assertEqual(len(errors),1)
            self.assertIn('numpy',errors[0])
    def test_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(check(tmp,imports=False))
            for name in ('whisper/model.bin','whisper/config.json','whisper/tokenizer.json','vi_VN-vais1000-medium.onnx','vi_VN-vais1000-medium.onnx.json'):
                p=Path(tmp)/'models'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'test')
            self.assertEqual(check(tmp,imports=False),[])
    def test_preflight_exact_python(self):
        with patch('supervisor.subprocess.run') as run:
            run.return_value.returncode=2
            self.assertFalse(voice_preflight({}))
            self.assertEqual(run.call_args.args[0][0],sys.executable)
            run.return_value.returncode=0
            self.assertTrue(voice_preflight({}))
    def test_voice_failure_does_not_stop_core(self):
        self.assertEqual(failure_action('voice'),'disable')
        self.assertEqual(failure_action('core'),'stop')
