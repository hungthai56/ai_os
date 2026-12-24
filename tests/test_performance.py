import sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from performance import plan,cpu_percent
from speech_pipeline import play_stream
from voice import split_sentence

class PerformanceTests(unittest.TestCase):
    def test_cpu_math(self):
        self.assertEqual(cpu_percent((10,20),(15,40)),75)
        self.assertIsNone(cpu_percent((10,20),(10,20)))
    def test_guard(self):
        self.assertFalse(plan('balanced',500,True)['allowed'])
        self.assertFalse(plan('quality',2500,False)['allowed'])
        self.assertEqual(plan('balanced',1200,True)['mode'],'conserve')
        self.assertEqual(plan('balanced',1200,True)['options']['num_predict'],80)
        self.assertEqual(plan('balanced',1200,True,False)['mode'],'normal')
        self.assertTrue(plan('balanced',None,None)['allowed'])
    def test_busy_and_local_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:self.fail('must not infer'))
            with core.lock:
                self.assertEqual(core.execute('Tại sao trời mưa?')['kind'],'busy')
                self.assertEqual(core.execute('Mấy giờ rồi?')['kind'],'action')
                self.assertFalse(core.warmup()['ok'])
                self.assertFalse(core.unload()['ok'])
                self.assertFalse(core.set_profile('quality')['ok'])
    def test_low_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp)
            with patch.object(core,'loaded',return_value=[]),patch('performance.hardware',return_value={'ram_available_mb':400}),patch('core.urlopen') as net:
                self.assertEqual(core.execute('Tại sao trời mưa?')['kind'],'low_memory')
                net.assert_not_called()
            self.assertFalse(core.lock.locked())
    def test_warm_and_unload(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp)
            with patch.object(core,'installed',return_value=['qwen2.5:1.5b']),patch.object(core,'loaded',side_effect=[[],['qwen2.5:1.5b'],[]]),patch('performance.hardware',return_value={'ram_available_mb':5000}),patch('core.local_json',return_value={}):
                self.assertTrue(core.warmup()['ok']); self.assertTrue(core.unload()['ok'])
            self.assertEqual(core.perf.status()['activity'],'idle')
    def test_unverified_unload(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp)
            with patch.object(core,'loaded',return_value=['qwen2.5:1.5b']),patch('core.local_json',return_value={}):
                self.assertFalse(core.unload()['ok'])
            self.assertFalse(core.lock.locked())
    def test_stream_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:'Xin chào!')
            stream=core.stream('Chào bạn')
            next(stream); self.assertTrue(core.lock.locked()); stream.close()
            self.assertFalse(core.lock.locked())
    def test_playback_overlap(self):
        spoken=[]; first=threading.Event()
        def speak(t): spoken.append(t); first.set()
        def source():
            yield 'Xin chào! '
            self.assertTrue(first.wait(2))
            yield 'Bạn khỏe không?'
        play_stream(source(),speak,split_sentence)
        self.assertEqual(spoken,['Xin chào!','Bạn khỏe không?'])
    def test_playback_failure(self):
        def fail(_): raise RuntimeError('speaker')
        with self.assertRaises(RuntimeError): play_stream(iter(['Xin chào!']),fail,split_sentence)
if __name__=='__main__': unittest.main()
