import os,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'app'))
from core import Core,Handler,ThreadingHTTPServer,local_json
from speaker_queue import SpeakerQueue
from voice_check import check
from supervisor import voice_preflight
from voice import run_speaker
class SpeakerTests(unittest.TestCase):
    def test_queue(self):
        q=SpeakerQueue(True)
        for i in range(4):q.put(str(i))
        self.assertEqual([q.take(),q.take(),q.take(),q.take()],['1','2','3',None])
        q.put('test');q.clear();self.assertIsNone(q.take())
        self.assertFalse(SpeakerQueue().put('test'))
    def test_speaker_dependencies_no_whisper(self):
        with tempfile.TemporaryDirectory() as tmp,patch('voice_check.importlib.import_module') as loader:
            for name in ('vi_VN-vais1000-medium.onnx','vi_VN-vais1000-medium.onnx.json'):
                p=Path(tmp)/'models'/name;p.parent.mkdir(exist_ok=True);p.write_bytes(b'test')
            self.assertEqual(check(tmp,speaker_only=True),[])
            self.assertNotIn('faster_whisper',[c.args[0] for c in loader.call_args_list])
    def test_preflight(self):
        with patch('supervisor.subprocess.run') as run:
            run.return_value.returncode=0
            self.assertTrue(voice_preflight({},True))
            self.assertIn('--speaker-only',run.call_args.args[0])
    def test_worker_reads_text(self):
        speak=Mock();reporter=Mock()
        with patch('voice.local_json',side_effect=[{'text':'Xin chào!'},KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):run_speaker(speak,reporter)
        speak.assert_called_once_with('Xin chào!')
        reporter.mark.assert_any_call('speaking')
    def test_http_keyboard_reply(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'HUNG_SPEAKER_ONLY':'1'}):
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.core=Core(tmp,chat=lambda _:'Xin chào!')
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                self.assertTrue(local_json(base+'/api/status')['speaker_only'])
                result=local_json(base+'/api/chat',{'text':'Xin chào'})
                self.assertEqual(local_json(base+'/api/speaker/take',{})['text'],result['answer'])
                self.assertIsNone(local_json(base+'/api/speaker/take',{})['text'])
                local_json(base+'/api/chat',{'text':'Xin chào','speak':False})
                self.assertIsNone(local_json(base+'/api/speaker/take',{})['text'])
                from urllib.request import Request,urlopen
                import json
                req=Request(base+'/api/stream',data=json.dumps({'text':'Mấy giờ rồi?','speak':True}).encode(),headers={'Content-Type':'application/json'})
                with urlopen(req) as r:events=[json.loads(line) for line in r]
                self.assertEqual(local_json(base+'/api/speaker/take',{})['text'],''.join(e.get('delta','') for e in events))
            finally:server.shutdown();server.server_close();t.join()
