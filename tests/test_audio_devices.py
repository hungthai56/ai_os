import sys,unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from audio_devices import select,AudioConfigurationError,default_index,resample
def dev(name,ins,outs,rate,host=0):
    return {'name':name,'max_input_channels':ins,'max_output_channels':outs,'default_samplerate':rate,'hostapi':host}
def backend(devices,default=(-1,-1)):
    sd=Mock();sd.query_devices.return_value=devices;sd.query_hostapis.return_value=[{'name':'Windows WASAPI'}];sd.default.device=default;return sd
class AudioTests(unittest.TestCase):
    def test_no_default_selects_endpoint(self):
        sd=backend([dev('Speaker',0,2,48000),dev('Microphone',1,0,48000)])
        self.assertIsNone(default_index(sd,'input'))
        self.assertEqual(select(sd,'input')['index'],1)
        self.assertEqual(select(sd,'output')['index'],0)
    def test_native_rate_and_stereo(self):
        sd=backend([dev('Mic',2,0,48000)])
        def check(**kw):
            if kw['samplerate']!=48000 or kw['channels']!=2:raise ValueError('unsupported')
        sd.check_input_settings.side_effect=check
        d=select(sd,'input')
        self.assertEqual((d['selected_rate'],d['channels']),(48000,2))
    def test_no_microphone(self):
        sd=backend([dev('Speaker',0,2,48000)])
        with self.assertRaises(AudioConfigurationError):select(sd,'input')
        sd.check_input_settings.assert_not_called()
    def test_explicit_index_is_respected(self):
        sd=backend([dev('Mic',1,0,48000)])
        with self.assertRaises(AudioConfigurationError):select(sd,'input',9)
        sd.check_input_settings.assert_not_called()
    def test_default_preferred(self):
        sd=backend([dev('Mic A',1,0,16000),dev('Mic B',1,0,16000)],(1,-1))
        self.assertEqual(select(sd,'input')['index'],1)
    def test_resampling(self):
        try:import numpy as np
        except ImportError:self.skipTest('optional NumPy')
        self.assertEqual(len(resample(np.ones(48000,dtype=np.float32),48000,16000,np)),16000)
        self.assertEqual(len(resample(np.ones(22050,dtype=np.int16),22050,48000,np)),48000)

    def test_backend_specific_error(self):
        class PortAudioError(Exception):pass
        sd=backend([dev('Unavailable',1,0,16000),dev('Mic',1,0,16000)])
        def check(**kw):
            if kw['device']==0:raise PortAudioError('invalid device')
        sd.check_input_settings.side_effect=check
        self.assertEqual(select(sd,'input')['index'],1)
