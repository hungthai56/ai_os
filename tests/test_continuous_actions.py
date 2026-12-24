import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from media import parse
from media_context import reference

class ContinuousActionsTests(unittest.TestCase):
    title='Một bước yêu vạn dặm đau'
    def query(self,browser):
        return parse_qs(urlsplit(browser.call_args.args[0]).query)['search_query'][0]
    def test_screenshot_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            def chat(messages):
                calls.append(messages)
                return 'Bài hát "Một bước yêu vạn dặm đau" là một ca khúc về tình yêu.'
            core=Core(tmp,chat=chat)
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(core.execute('Mở YouTube')['kind'],'action')
                self.assertEqual(core.execute('Tôi gợi ý bài hát “Một bước yêu vạn dặm đau”.')['kind'],'chat')
                self.assertTrue(any(m['content']=='Mở YouTube' for m in calls[-1]))
                self.assertEqual(core.execute('mở youtube bài  “Một bước yêu vạn dặm đau”.')['kind'],'action')
                self.assertEqual(self.query(browser),self.title)
                self.assertEqual(core.execute('Ok mở bài đó trong youtube cho tôi')['kind'],'action')
                self.assertEqual(self.query(browser),self.title)
                self.assertEqual(len(calls),1)
    def test_recommend_then_act(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:'Tôi gợi ý bài hát “Một bước yêu vạn dặm đau”.')
            core.execute('Gợi ý một bài nhạc buồn')
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(core.execute('Mở YouTube bài đó')['kind'],'action')
                self.assertEqual(self.query(browser),self.title)
                self.assertEqual(core.execute('Mở trên YouTube')['kind'],'action')
                self.assertEqual(self.query(browser),self.title)
    def test_user_title_beats_hallucination(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:'Bài hát "Tên khác" rất hay.')
            core.execute('Tôi gợi ý bài hát “Một bước yêu vạn dặm đau”.')
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(core.execute('Mở bài đó')['kind'],'action')
                self.assertEqual(self.query(browser),self.title)
    def test_real_search_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:self.fail('no inference'))
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(core.execute('Tìm giúp tôi bài nhạc buồn')['kind'],'action')
                self.assertEqual(self.query(browser),'bài nhạc buồn')
            restarted=Core(tmp,chat=lambda _:self.fail('no inference'))
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(restarted.execute('Mở bài đó')['kind'],'action')
                self.assertEqual(self.query(browser),'bài nhạc buồn')
            with core.connect() as c:self.assertEqual(c.execute('SELECT count(*) FROM history').fetchone()[0],2)
    def test_no_stale_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:'Trời nắng.')
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                core.execute('Mở YouTube bài Nơi này có anh')
                core.execute('Hỏi về thời tiết')
                self.assertEqual(core.execute('Mở bài đó')['kind'],'clarification')
                self.assertEqual(browser.call_count,1)
    def test_variants(self):
        for phrase in ('Mở YouTube bài “Một bước yêu vạn dặm đau”','Mở Youtube bài hát Một bước yêu vạn dặm đau','Mở bài Một bước yêu vạn dặm đau','Mở YouTube Một bước yêu vạn dặm đau'):
            self.assertEqual(parse(phrase),('youtube',self.title))
        self.assertTrue(reference('Mở Youtube bài đó'))
        self.assertIsNone(parse('Bạn có biết YouTube là gì không?'))
        self.assertIsNone(parse('Tôi không muốn mở YouTube'))
