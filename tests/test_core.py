import json,sys,tempfile,unittest,threading,urllib.request,urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core,Handler,ThreadingHTTPServer,local_json
from voice import wake_command,split_sentence
class TestCore(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.calls=[]
        def chat(msgs): self.calls.append(msgs); return 'Xin chào!'
        self.core=Core(self.temp.name,chat=chat)
    def tearDown(self): self.temp.cleanup()
    def test_notes_persist(self):
        self.assertEqual(self.core.execute('Ghi nhớ: tưới cây')['kind'],'action')
        self.assertIn('tưới cây',Core(self.temp.name).execute('Bạn nhớ gì?')['answer']); self.assertEqual(self.calls,[])
    def test_time(self): self.assertRegex(self.core.execute('Mấy giờ rồi?')['answer'],r'\d\d:\d\d')
    def test_no_unsupported_execution(self):
        self.assertEqual(self.core.execute('Xóa tất cả file')['kind'],'unsupported'); self.assertFalse(self.calls)
    def test_chat_context(self):
        self.core.execute('Xin chào'); self.core.execute('Bạn khỏe không?'); self.assertTrue(any(m['content']=='Xin chào' for m in self.calls[-1]))
    def test_reminder(self):
        self.core.execute('Nhắc tôi sau 1 phút uống nước'); self.assertEqual(self.core.due(),[])
        with self.core.connect() as c: c.execute('UPDATE reminders SET due=0')
        r=self.core.due()[0]; self.assertEqual(r['text'],'uống nước'); self.assertTrue(self.core.ack(r['id'])); self.assertEqual(self.core.due(),[])
    def test_unavailable(self):
        def bad(m): raise OSError('offline')
        self.core.chat=bad; self.assertEqual(self.core.execute('Tại sao trời mưa?')['kind'],'unavailable')
    def test_no_history(self):
        self.core.cfg['save_history']=False; self.core.execute('hello')
        with self.core.connect() as c: self.assertEqual(c.execute('SELECT count(*) FROM history').fetchone()[0],0)
    def test_wake(self):
        self.assertEqual(wake_command('Hùng AI ơi, mấy giờ rồi?'),'mấy giờ rồi'); self.assertIsNone(wake_command('Chào bạn')); self.assertEqual(wake_command('Hùng AI ơi!'),'')
    def test_sentence(self):
        self.assertEqual(split_sentence('Xin chào! Bạn'),(['Xin chào!'],'Bạn'))
        self.assertEqual(split_sentence('Bạn',True),(['Bạn'],''))
    def test_stream(self):
        self.assertEqual(list(self.core.stream('Xin chào')),[{'delta':'Xin chào!'},{'done':True,'kind':'chat'}])
    def test_http(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler); server.core=self.core
        t=threading.Thread(target=server.serve_forever,daemon=True); t.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            self.assertEqual(local_json(base+'/api/chat',{'text':'Mấy giờ rồi?'})['kind'],'action')
            with urllib.request.urlopen(base) as r: self.assertIn(b'HUNG AI OS',r.read())
            req=urllib.request.Request(base+'/api/stream',data=b'{"text":"hello"}',headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req) as r: self.assertEqual([json.loads(x) for x in r][-1],{'done':True,'kind':'chat'})
            req=urllib.request.Request(base+'/api/chat',data=b'{"text":"hello"}',headers={'Content-Type':'application/json','Origin':'https://evil.example'})
            with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req)
            self.assertEqual(e.exception.code,403)
        finally: server.shutdown(); server.server_close(); t.join()
if __name__=='__main__': unittest.main()
