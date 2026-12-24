"""Offline recovery of locally generated Hung AI SQLite backups.
Stop all Core/Voice/supervisor processes before running. No remote restore API.
"""
import argparse
from contextlib import closing,contextmanager
import datetime as dt
import os
from pathlib import Path
import socket
import sqlite3
import tempfile
import uuid
from management import Management,read_overrides,atomic_json

EXPECTED={'notes':['id','text','created'],'history':['id','user','assistant'],'reminders':['id','text','due','acknowledged'],'settings':['key','value']}

@contextmanager
def reserve_port():
    with socket.socket() as s:
        if os.name=='nt' and hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        s.bind(('127.0.0.1',8765))
        s.listen(1)
        yield

def validate_db(path):
    if not path.is_file() or path.is_symlink(): raise ValueError('Backup not found.')
    if path.stat().st_size>128*1024*1024: raise ValueError('Backup exceeds 128 MB recovery limit.')
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('Database integrity check failed.')
        objects=db.execute("SELECT type,name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'").fetchall()
        if set(objects)!={('table',name) for name in EXPECTED}: raise ValueError('Unexpected schema.')
        for table,cols in EXPECTED.items():
            if [r[1] for r in db.execute('PRAGMA table_info('+table+')')]!=cols: raise ValueError('Unexpected columns.')
    return True

def restore(directory,name):
    directory=Path(directory); live=directory/'memory.sqlite3'
    manager=Management(directory,{},live); source=manager.backup_path(name)
    if source is None: raise ValueError('Choose an existing local Hung AI backup.')
    validate_db(source)
    # No replacement of a live or WAL database. Reserve default port in CLI.
    if not live.is_file() or live.is_symlink(): raise ValueError('Existing memory database required.')
    if any(Path(str(live)+suffix).exists() for suffix in ('-wal','-shm','-journal')):
        raise ValueError('SQLite sidecar files exist. Close Core cleanly; do not delete these files manually.')
    safety=manager.backup()
    if not safety.get('ok'): raise ValueError('Safety backup failed; original database unchanged.')
    # Stage a fresh SQLite backup, check it, then replace atomically on same filesystem.
    fd,temp=tempfile.mkstemp(prefix='restore-',suffix='.sqlite3',dir=directory);os.close(fd)
    staged=Path(temp)
    try:
        with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(staged)) as dst:
            src.backup(dst)
        validate_db(staged)
        os.replace(staged,live)
    finally:
        staged.unlink(missing_ok=True)
    return safety['name']

def config_backup(directory):
    directory=Path(directory)
    value=read_overrides(directory)
    path=directory/'backups'/('local-settings-'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]+'.json')
    atomic_json(path,value)
    return path

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',default=os.environ.get('HUNG_DATA',str(Path.home()/'.hung-ai-preview') if os.name=='nt' else '/var/lib/hung-ai'))
    p.add_argument('command',nargs='?',choices=['list','restore','config-backup'],default='list')
    a=p.parse_args();directory=Path(a.data);m=Management(directory,{},directory/'memory.sqlite3')
    try:
        if a.command=='config-backup': print(config_backup(directory)); return 0
        items=m.list_backups()
        for i,item in enumerate(items,1): print(f"{i}. {item['name']} ({item['size']} bytes)")
        if a.command=='list': return 0
        if not items: raise ValueError('No local backups.')
        n=int(input('Choose backup number (0 cancels): '))
        if n==0:return 0
        if not 1<=n<=len(items):raise ValueError('Invalid selection.')
        print('Restore replaces current notes, chat, reminders and model profile. A safety backup is required. Old reminders may become due again.')
        if input('Type RESTORE to confirm: ')!='RESTORE':return 0
        with reserve_port(): safety=restore(directory,items[n-1]['name'])
        print('Restored. Previous data preserved in '+safety+'. Restart Core and Voice.')
        return 0
    except (OSError,ValueError,sqlite3.Error) as e:
        print('Recovery refused/failed:',e);return 1
if __name__=='__main__':raise SystemExit(main())
