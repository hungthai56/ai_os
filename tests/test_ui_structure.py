import re,unittest
from html.parser import HTMLParser
from pathlib import Path

class Markup(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.tabs=[];self.pages=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if 'data-tab' in a:self.tabs.append(a['data-tab'])
        if 'data-page' in a:self.pages.append(a['data-page'])

class UITests(unittest.TestCase):
    def test_contract(self):
        source=(Path(__file__).resolve().parents[1]/'app'/'index.html').read_text(encoding='utf-8')
        p=Markup();p.feed(source)
        self.assertEqual(len(p.ids),len(set(p.ids)))
        self.assertEqual(set(p.tabs),set(p.pages))
        self.assertEqual(set(p.pages),{'chat','voice','home','vision','resources','settings'})
        js=source.split('<script>',1)[1]
        for ref in re.findall(r"\$\('#([\w-]+)'\)",js):
            self.assertIn(ref,p.ids)
        for key in ('tts_engine','tts_style','tts_speed','tts_online_consent','input_device','output_device','voice_threshold','stt_threads','followup_seconds','voice_silence_ms','camera_index','save_history','adaptive_performance','desktop_actions','media_actions'):
            self.assertIn('cfg-'+key,p.ids)
