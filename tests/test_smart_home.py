import os,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from smart_home import SmartHome,HomeAssistant,local_url,matches
from core import Core,Handler,ThreadingHTTPServer,local_json

class SmartHomeTests(unittest.TestCase):
    def test_demo(self):
        h=SmartHome({})
        self.assertEqual(h.mode,'demo')
        self.assertIn('Mô phỏng',h.command('ceiling','on')['message'])
        self.assertEqual(h.read('ceiling')['state'],'on')
        self.assertTrue(h.command('ac','temperature',25)['ok'])
        self.assertEqual(h.read('ac')['target'],25)
        self.assertFalse(h.command('ac','temperature',35)['ok'])
        self.assertFalse(h.command('pump','on')['ok'])
        self.assertEqual(h.read('pump')['state'],'off')
    def test_demo_no_network(self):
        with patch('smart_home.HomeAssistant') as ha:
            h=SmartHome({}); h.refresh(); h.command('fan','on'); ha.assert_not_called()
    def test_route(self):
        h=SmartHome({})
        self.assertEqual(h.route('bat den tran nhe')[0],'action')
        self.assertEqual(h.route('dat dieu hoa 26 do')[0],'action')
        self.assertEqual(h.route('bat bom')[0],'unsupported')
        self.assertIsNone(h.route('mo cmd'))
        self.assertIn('42',h.route('do am dat')[1])
    def test_lock(self):
        with patch('smart_home.HomeAssistant') as cls:
            h=SmartHome({'smart_home':{'mode':'home_assistant'}})
            cls.return_value.entities={'ceiling':'light.room'}
            cls.return_value.command.return_value=({'state':'on'},True)
            self.assertFalse(h.command('ceiling','on')['ok'])
            cls.return_value.command.assert_not_called()
            self.assertTrue(h.arm(True)['ok'])
            self.assertTrue(h.command('ceiling','on')['ok'])
            h.armed_until=0
            self.assertFalse(h.command('ceiling','off')['ok'])
            self.assertEqual(cls.return_value.command.call_count,1)
    def test_no_false_success(self):
        with patch('smart_home.HomeAssistant') as cls:
            h=SmartHome({'smart_home':{'mode':'home_assistant'}})
            cls.return_value.entities={'fan':'fan.room'}
            cls.return_value.command.return_value=({'state':'off'},False)
            h.arm(True); self.assertFalse(h.command('fan','on')['ok'])
            cls.return_value.command.side_effect=OSError()
            self.assertFalse(h.command('fan','on')['ok'])
            self.assertEqual(h.states['fan']['state'],'unavailable')
    def test_urls(self):
        self.assertEqual(local_url('http://192.168.1.2:8123/'),'http://192.168.1.2:8123')
        for url in ('https://example.org','http://169.254.169.254','http://192.168.1.2/x','http://u:p@192.168.1.2','http://192.168.1.2?x'):
            with self.assertRaises(ValueError): local_url(url)
    def test_ha_state_and_verify(self):
        with patch.dict(os.environ,{'HUNG_HA_TOKEN':'test'}):
            ha=HomeAssistant({'url':'http://127.0.0.1:8123','entities':{'ac':'climate.room','temperature':'sensor.temp'}})
        ha.request=Mock(side_effect=[{'unit_system':{'temperature':'°C'}},[],{'entity_id':'climate.room','state':'cool','attributes':{'temperature':25}}])
        state,ok=ha.command('ac','temperature',25)
        self.assertTrue(ok); self.assertEqual(state['target'],25)
        ha.request=Mock(return_value={'unit_system':{'temperature':'°F'}})
        with self.assertRaises(ValueError): ha.command('ac','temperature',25)
        self.assertEqual(ha.request.call_count,1)
        ha.request=Mock(return_value={'entity_id':'sensor.temp','state':'80','attributes':{'unit_of_measurement':'°F'}})
        self.assertEqual(ha.state('temperature')['state'],'unknown')
    def test_core_and_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:self.fail('must bypass model'))
            self.assertEqual(core.execute('Bật đèn ngủ')['kind'],'action')
            self.assertIn('Mô phỏng',core.execute('Nhiệt độ phòng bao nhiêu?')['answer'])
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler); server.core=core
            t=threading.Thread(target=server.serve_forever,daemon=True); t.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                self.assertEqual(local_json(base+'/api/status')['smart_home']['mode'],'demo')
                self.assertTrue(local_json(base+'/api/home/command',{'device':'fan','op':'on'})['ok'])
                self.assertEqual(next(d for d in local_json(base+'/api/home/refresh',{})['devices'] if d['id']=='fan')['state'],'on')
            finally: server.shutdown();server.server_close();t.join()
if __name__=='__main__': unittest.main()
