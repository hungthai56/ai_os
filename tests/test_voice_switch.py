import os,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core,Handler,ThreadingHTTPServer,local_json
from voice import run_speaker
from voice_status import VoiceStatus

class SwitchTests(unittest.TestCase):
    def test_status_validation(self):
        v=VoiceStatus();v.update('speaking')
        self.assertTrue(v.update_tts({'requested':'hoaimy','actual':'piper','reason':'online_unavailable'}))
        self.assertEqual(v.snapshot()['tts']['actual'],'piper')
        self.assertFalse(v.update_tts({'requested':[],'actual':None,'reason':''}))
    def test_preview_strict_dispatch(self):
        normal=Mock();preview=Mock();reporter=Mock()
        with patch('voice.local_json',side_effect=[{'text':'Xin chào','preview':True},KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):run_speaker(normal,reporter,preview)
        normal.assert_not_called();preview.assert_called_once_with('Xin chào')
    def test_live_settings_and_preview(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'HUNG_SPEAKER_ONLY':'1'}):
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.core=Core(tmp,chat=lambda _:'Xin chào')
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                values={'tts_engine':'namminh','tts_style':'sweet','tts_speed':.9,'tts_online_consent':True}
                self.assertTrue(local_json(base+'/api/speaker/preview',{'values':values})['ok'])
                self.assertEqual(server.core.cfg['tts_engine'],'namminh')
                self.assertFalse(server.core.management.settings()['restart_required'])
                item=local_json(base+'/api/speaker/take',{})
                self.assertTrue(item['preview']);self.assertTrue(item['text'])
                local_json(base+'/api/voice/status',{'state':'speaking'})
                local_json(base+'/api/voice/tts',{'requested':'namminh','actual':'namminh','reason':''})
                self.assertEqual(local_json(base+'/api/status')['voice']['tts']['actual'],'namminh')
            finally:server.shutdown();server.server_close();t.join()
