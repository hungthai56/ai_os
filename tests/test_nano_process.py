import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from nano_process import NanoProcess

class NanoProcessTests(unittest.TestCase):
    def test_reuse_worker_and_idle_release(self):
        with tempfile.TemporaryDirectory() as d:
            worker=Path(d)/'worker.py'
            worker.write_text("import sys,json,os\nfor line in sys.stdin:\n r=json.loads(line);print(json.dumps({'wav':str(os.getpid())+':'+r['voice']}),flush=True)\n",encoding='utf-8')
            proc=NanoProcess(sys.executable,worker,timeout=5,idle_seconds=0)
            try:
                a=proc.synthesize('one','Ái Hân',1)
                b=proc.synthesize('two','Trúc Ly',1)
                self.assertEqual(a.split(':')[0],b.split(':')[0])
                self.assertTrue(b.endswith('Trúc Ly'))
                proc.release_idle()
                self.assertIsNone(proc.proc)
            finally:proc.close()
    def test_worker_error_releases_process(self):
        with tempfile.TemporaryDirectory() as d:
            worker=Path(d)/'worker.py'
            worker.write_text("import sys\nfor line in sys.stdin:print('{}',flush=True)\n",encoding='utf-8')
            p=NanoProcess(sys.executable,worker,timeout=5)
            try:
                with self.assertRaises(ValueError):p.synthesize('one','Ái Hân',1)
                self.assertIsNone(p.proc)
            finally:p.close()
