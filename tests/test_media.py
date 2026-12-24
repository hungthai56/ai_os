import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from media import Media,parse,url_for,valid_url
class MediaTests(unittest.TestCase):
    def test_intents(self):
        for phrase,query in [('Mở YouTube và tìm Nơi này có anh','Nơi này có anh'),('Tìm nhạc Sơn Tùng M-TP trên YouTube','Sơn Tùng M-TP'),('Cho tôi nghe nhạc Trịnh Công Sơn','nhạc Trịnh Công Sơn'),('Mở bài hát Có chàng trai viết lên cây','Có chàng trai viết lên cây'),('Hãy mở YouTube và tìm nhạc Bolero nhé','nhạc Bolero')]:
            self.assertEqual(parse(phrase),('youtube',query))
        self.assertEqual(parse('Mở YouTube'),('youtube',''))
        self.assertIsNone(parse('YouTube là gì?'))
        self.assertIsNone(parse('Xóa file'))
    def test_encoding(self):
        url=url_for('youtube','A&B # tiếng Việt')
        self.assertEqual(parse_qs(urlsplit(url).query)['search_query'],['A&B # tiếng Việt'])
        self.assertTrue(valid_url(url));self.assertFalse(valid_url('https://www.youtube.com.evil.test/'))
        self.assertFalse(valid_url('file:///tmp/a'))
    def test_windows_direct(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp,chat=lambda _:self.fail('LLM should not run'))
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(c.execute('Tìm nhạc acoustic trên YouTube')['kind'],'action')
                self.assertTrue(browser.call_args.args[0].startswith('https://www.youtube.com/results?'))
            self.assertEqual(c.media.status()['last']['state'],'requested')
    def test_disabled(self):
        with patch('media.webbrowser.open_new_tab') as b:
            self.assertEqual(Media({'media_actions':False}).route('Mở YouTube')[0],'unsupported');b.assert_not_called()
    def test_kiosk_queue(self):
        with patch('media.os.name','posix'):
            m=Media({});m.route('Mở YouTube');item=m.take()
            self.assertTrue(valid_url(item['url']));self.assertIsNone(m.take())
            self.assertTrue(m.ack(item['id'],True));self.assertEqual(m.status()['last']['state'],'requested')
