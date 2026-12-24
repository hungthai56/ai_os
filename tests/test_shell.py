import sys,tempfile,unittest,threading
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core,Handler,ThreadingHTTPServer,local_json
from voice_status import VoiceStatus
class ShellTests(unittest.TestCase):
    def test_heartbeat_expiration(self):
        v=VoiceStatus()
        self.assertEqual(v.snapshot()['state'],'offline')
        with patch('voice_status.time.monotonic',return_value=100):
            self.assertTrue(v.update('listening'))
            self.assertFalse(v.update('invalid'))
            self.assertEqual(v.snapshot()['state'],'listening')
        with patch('voice_status.time.monotonic',return_value=113):
            self.assertFalse(v.snapshot()['online'])
    def test_ui_tabs(self):
        html=(Path(__file__).resolve().parents[1]/'app'/'index.html').read_text(encoding='utf-8')
        for tab in ('chat','home','vision','resources','settings'):
            self.assertEqual(html.count('data-page="'+tab+'"'),1)
            self.assertEqual(html.count('data-tab="'+tab+'"'),1)
        self.assertIn('id="standby"',html)
        self.assertIn('id="voice-label"',html)
    def test_voice_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=ThreadingHTTPServer(('127.0.0.1',0),Handler); s.core=Core(tmp)
            t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
            base=f'http://127.0.0.1:{s.server_port}'
            try:
                self.assertEqual(local_json(base+'/api/status')['voice']['state'],'offline')
                self.assertTrue(local_json(base+'/api/voice/status',{'state':'speaking'})['ok'])
                self.assertEqual(local_json(base+'/api/status')['voice']['state'],'speaking')
                with self.assertRaises(HTTPError): local_json(base+'/api/voice/status',{'state':[]})
            finally: s.shutdown();s.server_close();t.join()
if __name__=='__main__': unittest.main()
