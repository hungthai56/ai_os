import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from media import parse
from media_context import reference,resolve

class ContextTests(unittest.TestCase):
    def query(self,browser):
        return parse_qs(urlsplit(browser.call_args.args[0]).query)['search_query'][0]
    def test_reported_dialogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:'Bạn có thể muốn nghe bài "Bài Ca Đẹp" của nhạc sĩ Nguyễn Trí Hiếu. Đây là một bài hát rất buồn.')
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                core.execute('Mở YouTube')
                self.assertEqual(core.execute('tìm giúp tôi bài nhạc buồn')['kind'],'action')
                self.assertEqual(core.execute('Ok mở bài đó trong youtube cho tôi')['kind'],'action')
                self.assertEqual(self.query(browser),'bài nhạc buồn')
    def test_recover_from_old_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            old=Core(tmp)
            with old.connect() as db:
                db.execute('INSERT INTO history(user,assistant) VALUES (?,?)',('tìm giúp tôi bài nhạc buồn','Bạn có thể muốn nghe bài "Bài Ca Đẹp".'))
                db.execute('INSERT INTO history(user,assistant) VALUES (?,?)',('Ok mở bài đó trong youtube cho tôi','Xin lỗi, nhưng tôi không thể thực hiện yêu cầu này.'))
            core=Core(tmp,chat=lambda _:self.fail('no inference required'))
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(core.execute('Mở bài đó trên YouTube')['kind'],'action')
                self.assertEqual(self.query(browser),'Bài Ca Đẹp')
    def test_private_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,{'save_history':False},chat=lambda _:'Bài hát “Nơi này có anh”.')
            core.execute('Gợi ý một bài hát')
            with patch('media.os.name','nt'),patch('media.webbrowser.open_new_tab',return_value=True) as browser:
                self.assertEqual(core.execute('Phát bài đó')['kind'],'action')
                self.assertEqual(self.query(browser),'Nơi này có anh')
            with core.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM history').fetchone()[0],0)
            self.assertEqual(Core(tmp,{'save_history':False}).execute('Mở bài đó')['kind'],'clarification')
    def test_no_guess_and_multi(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,chat=lambda _:self.fail('no inference required'))
            with patch('media.webbrowser.open_new_tab') as browser:
                self.assertEqual(core.execute('Mở bài đó')['kind'],'clarification')
                core.remember_turn('Gợi ý bài hát','Bài hát "A" hoặc bài "B".')
                self.assertEqual(core.execute('Mở bài đó')['kind'],'clarification')
                core.remember_turn('Hỏi về thời tiết','Trời nắng.')
                self.assertEqual(core.execute('Mở bài đó')['kind'],'clarification')
                browser.assert_not_called()
    def test_disable(self):
        with tempfile.TemporaryDirectory() as tmp:
            core=Core(tmp,{'media_actions':False})
            core.remember_turn('Gợi ý bài hát','Bài hát "A".')
            self.assertEqual(core.execute('Mở bài đó')['kind'],'unsupported')
    def test_direct_polite(self):
        self.assertEqual(parse('Ok mở Nơi này có anh trong YouTube cho tôi'),('youtube','Nơi này có anh'))
        self.assertTrue(reference('Ok mở bài đó trong youtube cho tôi'))
        self.assertFalse(reference('Bài đó tên gì?'))
        self.assertFalse(reference('Bạn có biết bài đó không?'))
        self.assertEqual(resolve([('Gợi ý bài hát','Bài hát **Nơi này có anh**.')]),['Nơi này có anh'])
