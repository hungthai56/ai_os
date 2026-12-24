import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from resources import hardware,options,throughput
from actions import desktop
class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.core=Core(self.t.name)
    def tearDown(self): self.t.cleanup()
    def test_defaults(self):
        self.assertEqual(self.core.profile,'balanced')
        self.assertEqual(options('balanced')['num_thread'],2)
        self.assertEqual(options('balanced')['num_gpu'],0)
    def test_profile_persistence(self):
        with patch.object(self.core,'installed',return_value=['qwen2.5:3b']),patch('core.local_json',return_value={}):
            self.assertTrue(self.core.set_profile('quality')['ok'])
        self.assertEqual(Core(self.t.name).profile,'quality')
    def test_missing_model(self):
        with patch.object(self.core,'installed',return_value=[]):
            self.assertFalse(self.core.set_profile('quality')['ok'])
        self.assertEqual(self.core.profile,'balanced')
    def test_reject_invalid(self):
        self.assertFalse(self.core.set_profile('arbitrary')['ok'])
        self.assertFalse(self.core.set_profile([])['ok'])
    def test_unload_failure(self):
        with patch.object(self.core,'installed',return_value=['qwen2.5:3b']),patch('core.local_json',side_effect=OSError):
            self.assertFalse(self.core.set_profile('quality')['ok'])
        self.assertEqual(self.core.profile,'balanced')
    def test_hardware(self):
        self.assertIn('disk_free_mb',hardware(self.t.name))
    def test_throughput(self):
        self.assertEqual(throughput({'eval_count':20,'eval_duration':2000000000}),10.0)
        self.assertIsNone(throughput({}))
    def test_desktop_default_disabled(self):
        self.assertEqual(desktop('mo notepad')[0],'unsupported')
        self.assertIsNone(desktop('mo cmd'))
    def test_unsafe_actions(self):
        self.assertEqual(self.core.execute('Mở cmd')['kind'],'unsupported')
        self.assertEqual(self.core.execute('Xóa file')['kind'],'unsupported')
    def test_ram_command(self):
        with patch('core.hardware',return_value={'ram_available_mb':3000,'ram_total_mb':8000}):
            self.assertIn('3000',self.core.execute('Kiểm tra RAM')['answer'])
