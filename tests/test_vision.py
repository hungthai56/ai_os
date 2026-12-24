import json,sys,tempfile,threading,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from vision import Vision,describe
from core import Core,Handler,ThreadingHTTPServer,local_json

class VisionTests(unittest.TestCase):
    def test_default_private(self):
        v=Vision({})
        with patch('vision.subprocess.run') as run:
            self.assertFalse(v.capture()['ok']); run.assert_not_called()
    def test_enable_and_capture(self):
        v=Vision({}); self.assertTrue(v.set_enabled(True)['ok'])
        data={'ok':True,'faces':1,'light':'normal','jpeg':'demo'}
        with patch('vision.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(data),'')) as run:
            self.assertNotIn('jpeg',v.capture()); self.assertIn('jpeg',v.capture(True)); self.assertIn('--preview',run.call_args.args[0]); self.assertEqual(run.call_args.kwargs['timeout'],15)
        self.assertTrue(v.set_enabled(False)['ok']); self.assertFalse(v.capture()['ok'])
    def test_timeout_releases_lock(self):
        v=Vision({'vision_enabled':True})
        with patch('vision.subprocess.run',side_effect=subprocess.TimeoutExpired([],15)):
            self.assertFalse(v.capture()['ok'])
        self.assertFalse(v.lock.locked())
    def test_busy_and_validation(self):
        v=Vision({'vision_enabled':True,'camera_index':99})
        self.assertFalse(v.capture()['ok']); self.assertFalse(v.set_enabled('yes')['ok'])
        with v.lock:
            self.assertFalse(v.capture()['ok']); self.assertFalse(v.set_enabled(False)['ok'])
    def test_voice_direct(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:self.fail('should bypass LLM'))
            self.assertEqual(core.execute('Camera thấy gì?')['kind'],'unavailable')
            with patch.object(core.vision,'capture',return_value={'ok':True,'faces':0,'light':'dark'}):
                r=core.execute('Phòng có tối không?'); self.assertEqual(r['kind'],'action'); self.assertIn('khá tối',r['answer'])
    def test_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler); server.core=Core(tmp)
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                self.assertFalse(local_json(base+'/api/status')['vision']['enabled'])
                self.assertTrue(local_json(base+'/api/vision/enable',{'enabled':True})['ok'])
                with patch.object(server.core.vision,'capture',return_value={'ok':True,'faces':0,'light':'normal'}):
                    self.assertTrue(local_json(base+'/api/vision/capture',{'preview':True})['ok'])
                self.assertFalse(local_json(base+'/api/vision/enable',{'enabled':False})['enabled'])
            finally: server.shutdown(); server.server_close(); thread.join()
    def test_synthetic_frames(self):
        try: import cv2; import numpy as np
        except ImportError: self.skipTest('optional OpenCV not installed')
        from vision_worker import analyze
        for intensity,label in [(10,'dark'),(125,'normal'),(240,'bright')]:
            result,frame=analyze(np.full((480,640,3),intensity,dtype=np.uint8),cv2)
            self.assertTrue(result['ok']); self.assertEqual(result['faces'],0); self.assertEqual(result['light'],label); self.assertEqual(frame.shape[1],480)
if __name__=='__main__': unittest.main()
