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
                self.assertEqual(voice.synthesize('xin chào'),'offline')
                edge.assert_not_called()
    def test_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'nano'},d,Mock())
            with patch.object(voice,'nano',side_effect=ValueError),patch.object(voice,'local',return_value='offline'):
                self.assertEqual(voice.synthesize('xin chào'),'offline')
                self.assertTrue(voice.failed)
    def test_settings(self):
        self.assertEqual(validate({'tts_engine':'hoaimy','tts_speed':1.0,'tts_style':'sweet','tts_online_consent':True})['tts_engine'],'hoaimy')
        for v in ({'tts_speed':2},{'tts_engine':'arbitrary'},{'tts_style':'bad'},{'tts_online_consent':'yes'}):
            with self.assertRaises(ValueError):validate(v)

    def test_change_engine_retries_after_failure(self):
        with tempfile.TemporaryDirectory() as d:
            voice=NaturalVoice({'tts_engine':'nano'},d,Mock())
            with patch.object(voice,'nano',side_effect=ValueError),patch.object(voice,'local',return_value='offline'):
                self.assertEqual(voice.synthesize('Xin chào'),'offline')
                self.assertEqual(voice.status()['actual'],'piper')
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
