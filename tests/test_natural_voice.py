import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from natural_voice import NaturalVoice,clean,chunks
from management import validate
class NaturalVoiceTests(unittest.TestCase):
    def test_clean_and_chunk(self):
        self.assertEqual(clean('**Xin chào** https://example.com'), 'Xin chào liên kết')
        self.assertTrue(all(len(x)<=420 for x in chunks('xin chào '*200)))
    def test_consent(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'hoaimy'},d,Mock())
            with patch.object(voice,'local',return_value='offline'),patch('natural_voice.edge_bytes') as edge:
                with self.assertRaises(ValueError):voice.synthesize('xin chào')
                edge.assert_not_called()
                self.assertIsNone(voice.actual)
    def test_no_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'nano'},d,Mock())
            with patch.object(voice,'nano',side_effect=ValueError),patch.object(voice,'local') as local:
                with self.assertRaises(ValueError):voice.synthesize('xin chào')
                self.assertTrue(voice.failed)
                local.assert_not_called()
                self.assertIsNone(voice.actual)
    def test_settings(self):
        self.assertEqual(validate({'tts_engine':'hoaimy','tts_speed':1.0,'tts_style':'sweet','tts_online_consent':True})['tts_engine'],'hoaimy')
        for v in ({'tts_speed':2},{'tts_engine':'arbitrary'},{'tts_style':'bad'},{'tts_online_consent':'yes'}):
            with self.assertRaises(ValueError):validate(v)

    def test_change_engine_retries_after_failure(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'nano'},d,Mock())
            with patch.object(voice,'nano',side_effect=ValueError),patch.object(voice,'local',return_value='offline'):
                with self.assertRaises(ValueError):voice.synthesize('Xin chào')
                self.assertIsNone(voice.status()['actual'])
            voice.configure({'tts_engine':'hoaimy','tts_online_consent':True})
            with patch('natural_voice.edge_bytes',return_value=b'mp3') as edge,patch('natural_voice.decode_mp3',return_value='female'):
                self.assertEqual(voice.synthesize('Xin chào'),'female')
                edge.assert_awaited_once_with('Xin chào','vi-VN-HoaiMyNeural',1.)
            voice.configure({'tts_engine':'namminh','tts_online_consent':True,'tts_speed':.9})
            with patch('natural_voice.edge_bytes',return_value=b'mp3') as edge,patch('natural_voice.decode_mp3',return_value='male'):
                self.assertEqual(voice.synthesize('Xin chào'),'male')
                edge.assert_awaited_once_with('Xin chào','vi-VN-NamMinhNeural',.9)
                self.assertEqual(voice.status()['actual'],'namminh')
    def test_preview_never_falls_back(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'nano'},d,Mock())
            with patch.object(voice,'nano',side_effect=ValueError),patch.object(voice,'local') as local:
                with self.assertRaises(ValueError):voice.synthesize('test',strict=True)
                local.assert_not_called()
                self.assertIsNone(voice.status()['actual'])
            with patch.object(voice,'nano',return_value='native'):
                self.assertEqual(voice.synthesize('test',strict=True),'native')
                self.assertEqual(voice.status()['actual'],'nano')

    def test_all_nano_presets(self):
        from voice_presets import NANO_VOICES
        from unittest.mock import Mock
        import json
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'nano'},d,Mock())
            for engine,label in NANO_VOICES.items():
                voice.configure({'tts_engine':engine})
                self.assertEqual(validate({'tts_engine':engine})['tts_engine'],engine)
                with patch('natural_voice.Path.is_file',return_value=True),patch('natural_voice.NanoProcess') as factory,patch('natural_voice.read_wav',return_value='audio'):
                    voice.nano_worker=None
                    factory.return_value.synthesize.return_value='YQ=='
                    self.assertEqual(voice.synthesize('Xin chào'),'audio')
                    self.assertEqual(factory.return_value.synthesize.call_args.args[1],label)
                    self.assertEqual(voice.actual,engine)
    def test_intermittent_online_never_piper(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'hoaimy','tts_online_consent':True},d,Mock())
            with patch('natural_voice.edge_bytes',side_effect=[b'mp3',OSError('closed')]),patch('natural_voice.decode_mp3',return_value='audio'),patch.object(voice,'local') as local:
                self.assertEqual(voice.synthesize('first'),'audio')
                with self.assertRaises(ValueError):voice.synthesize('second')
                with self.assertRaises(ValueError):voice.synthesize('third')
                local.assert_not_called()
                self.assertEqual(voice.engine,'hoaimy')
                self.assertIsNone(voice.actual)
