import sys,tempfile,unittest,sqlite3
from pathlib import Path
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core
from recovery import restore,validate_db,config_backup
from management import read_overrides
class RecoveryTests(unittest.TestCase):
    def test_restore_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp);c.execute('Ghi nhớ: trước')
            backup=c.management.backup()['name']
            c.execute('Ghi nhớ: sau')
            safety=restore(tmp,backup)
            self.assertNotEqual(safety,backup)
            with closing(sqlite3.connect(c.db)) as db:self.assertEqual(db.execute('SELECT text FROM notes').fetchall(),[('trước',)])
            with closing(sqlite3.connect(c.management.backup_path(safety))) as db:self.assertEqual(db.execute('SELECT count(*) FROM notes').fetchone()[0],2)
    def test_bad_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp)
            path=Path(tmp)/'invalid.sqlite3'
            with closing(sqlite3.connect(path)) as db:db.execute('CREATE TABLE bogus(x)')
            with self.assertRaises(ValueError):validate_db(path)
            with self.assertRaises(ValueError):restore(tmp,'../invalid.sqlite3')
            self.assertTrue(c.db.is_file())
    def test_sidecar_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp);name=c.management.backup()['name']
            side=Path(str(c.db)+'-wal');side.write_bytes(b'')
            with self.assertRaises(ValueError):restore(tmp,name)
            self.assertTrue(side.exists())
    def test_config_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp);c.management.save({'camera_index':2})
            path=config_backup(tmp)
            self.assertIn('"camera_index": 2',path.read_text(encoding='utf-8'))
            self.assertEqual(read_overrides(tmp),{'camera_index':2})
