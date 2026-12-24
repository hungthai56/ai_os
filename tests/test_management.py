import sys,tempfile,unittest,sqlite3,threading,json
from pathlib import Path
from contextlib import closing
from urllib.request import Request,urlopen
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from core import Core,Handler,ThreadingHTTPServer,local_json
from management import merged_config,validate

class ManagementTests(unittest.TestCase):
    def test_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp); m=c.management
            self.assertTrue(m.save({'camera_index':2,'save_history':False})['ok'])
            self.assertTrue(m.settings()['restart_required'])
            self.assertFalse(m.save({'stt_threads':99})['ok'])
            self.assertFalse(m.save({'smart_home':{}})['ok'])
            cfg=merged_config({'smart_home':{'mode':'demo'}},tmp)
            self.assertEqual(cfg['camera_index'],2);self.assertFalse(cfg['save_history'])
            self.assertEqual(cfg['smart_home']['mode'],'demo')
            self.assertFalse(Core(tmp,cfg).management.settings()['restart_required'])
    def test_invalid_values(self):
        for value in [[],{'voice_threshold':float('nan')},{'input_device':True},{'camera_index':10},{'save_history':'yes'}]:
            with self.assertRaises(ValueError): validate(value)
    def test_consistent_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Core(tmp);c.execute('Ghi nhớ: tưới cây')
            r=c.management.backup();self.assertTrue(r['ok'])
            p=c.management.backup_path(r['name'])
            with closing(sqlite3.connect(p)) as conn:
                self.assertEqual(conn.execute('PRAGMA quick_check').fetchone()[0],'ok')
                self.assertIn('tưới cây',conn.execute('SELECT text FROM notes').fetchone()[0])
            self.assertIsNone(c.management.backup_path('../memory.sqlite3'))
            self.assertEqual(len(c.management.list_backups()),1)
    def test_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.core=Core(tmp)
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                self.assertTrue(local_json(base+'/api/health')['ok'])
                self.assertTrue(local_json(base+'/api/settings',{'values':{'camera_index':1}})['ok'])
                self.assertEqual(local_json(base+'/api/settings')['saved']['camera_index'],1)
                backup=local_json(base+'/api/backup/create',{})
                req=Request(base+'/api/backup/download',data=json.dumps({'name':backup['name']}).encode(),headers={'Content-Type':'application/json'})
                with urlopen(req) as r:self.assertTrue(r.read().startswith(b'SQLite format 3\x00'))
                self.assertEqual(len(local_json(base+'/api/diagnostics')['backups']),1)
                with self.assertRaises(HTTPError):local_json(base+'/api/settings',{'values':{'desktop_actions':'true'}})
            finally:server.shutdown();server.server_close();t.join()
if __name__=='__main__':unittest.main()
