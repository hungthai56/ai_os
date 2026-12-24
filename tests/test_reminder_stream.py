import datetime as dt
import os,sys,tempfile,threading,unittest,json
from pathlib import Path
from unittest.mock import patch,Mock
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from reminder_intent import parse
from core import Core,Handler,ThreadingHTTPServer,local_json
from speech_chunks import StreamSpeech
from speaker_queue import SpeakerQueue
from voice import ReminderSpeaker

NOW=dt.datetime(2026,12,24,15,0,tzinfo=dt.timezone(dt.timedelta(hours=7)))
class ReminderTests(unittest.TestCase):
    def test_natural_clock(self):
        for phrase in ('tôi cần bạn nhắc uống nước vào 4h10 chiều','Nhắc tôi lúc 16:10 uống nước','Bạn hãy nhắc tôi uống nước vào 4 giờ 10 phút chiều'):
            kind,task,due=parse(phrase,NOW)
            self.assertEqual((kind,task,due.hour,due.minute),('create','uống nước',16,10),phrase)
        self.assertEqual(parse('Nhắc tôi uống nước lúc 7h sáng ngày mai',NOW)[2].day,25)
        self.assertEqual(parse('Nhắc tôi uống nước lúc 7h sáng',NOW)[2].day,25)
        self.assertEqual(parse('Nhắc tôi uống nước lúc 12h đêm',NOW)[2].hour,0)
    def test_relative_and_ambiguity(self):
        self.assertEqual(parse('Nhắc tôi sau 1 phút uống nước',NOW)[2],NOW+dt.timedelta(minutes=1))
        self.assertEqual(parse('Nhắc tôi uống nước sau 2 giờ',NOW)[2],NOW+dt.timedelta(hours=2))
        self.assertEqual(parse('Nhắc tôi uống nước vào 4h10',NOW)[0],'error')
        self.assertEqual(parse('Nhắc tôi uống nước lúc 25:99',NOW)[0],'error')
        self.assertIsNone(parse('Tôi không muốn nhắc uống nước',NOW))
        self.assertEqual(parse('Nhắc tôi uống nước mỗi ngày lúc 16:10',NOW)[0],'error')
    def test_persistence_and_followup(self):
        with tempfile.TemporaryDirectory() as d:
            c=Core(d,chat=lambda _:self.fail('reminders must not use LLM'))
            self.assertEqual(c.execute('Tôi cần bạn nhắc uống nước vào 4h10 chiều')['kind'],'action')
            self.assertEqual(Core(d).upcoming()[0]['text'],'uống nước')
            self.assertEqual(c.execute('Nhắc tôi tưới cây')['kind'],'clarification')
            self.assertEqual(c.execute('sau 5 phút')['kind'],'action')
            self.assertIn('tưới cây',c.execute('Liệt kê lời nhắc')['answer'])
    def test_alert_only_ack_on_success(self):
        a=ReminderSpeaker();speaker=Mock(side_effect=ValueError('offline'));reporter=Mock()
        with patch('voice.local_json',return_value=[{'id':1,'text':'uống nước'}]) as net:
            a.poll(speaker,reporter)
            self.assertEqual(net.call_count,1)
            self.assertIn(1,a.retry)
        a.next_poll=0;a.retry.clear();speaker.side_effect=None
        with patch('voice.local_json',side_effect=[[{'id':1,'text':'uống nước'}],{'ok':True}]) as net:
            a.poll(speaker,reporter)
            self.assertTrue(net.call_args.args[0].endswith('/api/ack'))

class StreamingTests(unittest.TestCase):
    def test_parts_before_finish_and_mute(self):
        q=SpeakerQueue(True);s=StreamSpeech(q)
        s.feed('Xin chào! Tôi ')
        self.assertEqual(q.take(),'Xin chào!')
        s.feed('đang trả lời. ')
        self.assertEqual(q.take(),'Tôi đang trả lời.')
        q.clear();s.feed('Không đọc nữa. ');s.finish();self.assertIsNone(q.take())
    def test_no_drop_normal_sentences(self):
        q=SpeakerQueue(True);s=StreamSpeech(q)
        for i in range(8):s.feed('Câu số '+str(i)+'. ')
        s.finish()
        self.assertEqual([q.take() for _ in range(8)],['Câu số '+str(i)+'.' for i in range(8)])
    def test_http_stream_early_audio(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'HUNG_SPEAKER_ONLY':'1'}):
            c=Core(tmp);release=threading.Event();first=threading.Event()
            def stream(_):
                yield {'delta':'Xin chào! '}
                first.set()
                release.wait(5)
                yield {'delta':'Câu cuối.'}
                yield {'done':True,'kind':'chat'}
            c.stream=stream
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.core=c
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f'http://127.0.0.1:{server.server_port}'
            req=Request(base+'/api/stream',data=json.dumps({'text':'hello','speak':True}).encode(),headers={'Content-Type':'application/json'})
            try:
                with urlopen(req,timeout=10) as r:
                    self.assertEqual(json.loads(r.readline())['delta'],'Xin chào! ')
                    self.assertTrue(first.wait(2))
                    self.assertEqual(local_json(base+'/api/speaker/take',{})['text'],'Xin chào!')
                    release.set();list(r)
                    self.assertEqual(local_json(base+'/api/speaker/take',{})['text'],'Câu cuối.')
            finally:release.set();server.shutdown();server.server_close();t.join()
    def test_agent_chat_streams_without_tool_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            c=Core(d,{'model':'qwen3.5:2b'})
            with patch.object(c,'agent_request',side_effect=AssertionError('unnecessary tools')),patch.object(c,'ollama',return_value=iter(['Xin chào! ','Bạn khỏe không?'])):
                self.assertEqual([x['delta'] for x in c.stream('Xin chào') if 'delta' in x],['Xin chào! ','Bạn khỏe không?'])
