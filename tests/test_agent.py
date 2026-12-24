import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from agent import run,execute
from media import valid_url
from performance import plan

def call(name,args):
    return {'function':{'name':name,'arguments':args}}
def response(*calls):
    return {'message':{'tool_calls':list(calls),'content':'I did it'}}

class AgentTests(unittest.TestCase):
    def test_native_tool_and_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp,{'model':'qwen3.5:2b'})
            c.remember_turn('Tôi muốn đi sân bay Đà Nẵng','Bạn muốn tìm đường không?')
            def model(messages,tools):
                self.assertTrue(any('sân bay' in m['content'] for m in messages))
                self.assertIn('directions',[t['function']['name'] for t in tools])
                return response(call('directions',{'destination':'Sân bay Đà Nẵng'}))
            with patch.object(c,'agent_request',side_effect=model),patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                r=c.execute('Ok chỉ đường giúp tôi đi')
                self.assertEqual(r['kind'],'action')
                url=browser.call_args.args[0]
                self.assertTrue(valid_url(url))
                self.assertEqual(parse_qs(urlsplit(url).query)['destination'],['Sân bay Đà Nẵng'])
                self.assertNotIn('I did it',r['answer'])
    def test_direct_maps_without_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp,chat=lambda _:self.fail('no inference'))
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as b:
                self.assertEqual(c.execute('Tìm quán cà phê trên Google Maps')['kind'],'action')
                self.assertEqual(parse_qs(urlsplit(b.call_args.args[0]).query)['query'],['quán cà phê'])
                self.assertEqual(c.execute('Chỉ đường đến sân bay Đà Nẵng')['kind'],'action')
    def test_no_action_on_capability_or_negation(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp)
            with patch('media.webbrowser.open_new_tab') as b:
                for user in ('Bạn có khả năng tra maps không?','Tôi không muốn mở YouTube','Tìm mật khẩu của tôi'):
                    self.assertEqual(execute(c,'search_maps',{'query':'test'},user)[0],'clarification')
                b.assert_not_called()
    def test_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp)
            self.assertEqual(execute(c,'shell',{'cmd':'whoami'},'mở web')[0],'unsupported')
            self.assertEqual(execute(c,'search_maps',{'query':[]},'tìm địa điểm')[0],'clarification')
            self.assertFalse(valid_url('https://www.google.com/maps/dir/?api=1&destination=A&evil=B'))
            self.assertFalse(valid_url('https://evil.test/maps/search/?api=1&query=A'))
            self.assertEqual(run(c,[{'role':'user','content':'mở web'}],lambda *_:response(call('search_google',{'query':'a'}),call('search_youtube',{'query':'b'})))[0],'clarification')
    def test_disabled_and_ram(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp,{'media_actions':False})
            self.assertEqual(execute(c,'search_maps',{'query':'Đà Nẵng'},'tìm Đà Nẵng')[0],'unsupported')
        self.assertFalse(plan('agent',3000,False)['allowed'])
        self.assertTrue(plan('agent_lite',3000,False)['allowed'])
    def test_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp,{'model':'qwen3.5:2b'})
            with patch.object(c,'loaded',return_value=[]),patch('performance.hardware',return_value={'ram_available_mb':6000}),patch('core.local_json',return_value=response(call('local_time',{}))) as net:
                c.agent_request([{'role':'user','content':'Giờ?'}],[])
                payload=net.call_args.args[1]
                self.assertFalse(payload['think']);self.assertFalse(payload['stream']);self.assertEqual(payload['model'],'qwen3.5:2b')
