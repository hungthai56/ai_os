"""Manual, non-destructive Git update and source rollback.
No automatic execution of downloaded code, no force/reset, no privilege escalation.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'app'))
from management import atomic_json
from recovery import reserve_port,config_backup

ALLOWED={'https://github.com/hungthai56/ai_os.git','https://github.com/hungthai56/ai_os','git@github.com:hungthai56/ai_os.git','ssh://git@github.com/hungthai56/ai_os.git'}
def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],encoding='utf-8',errors='replace',stderr=subprocess.STDOUT,timeout=120).strip()
def require_clean():
    if git('status','--porcelain','--untracked-files=normal'): raise ValueError('Working tree is not clean. Preserve your changes manually; no files overwritten.')
def validate_sha(value):
    if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{40}',value):raise ValueError('Invalid saved commit.')
    return value
def data_dir():
    return Path(os.environ.get('HUNG_DATA',str(Path.home()/'.hung-ai-preview') if os.name=='nt' else str(Path.home()/'.hung-ai-update')))
def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['check','update','rollback']);a=p.parse_args()
    d=data_dir();marker=d/'previous-source.json'
    try:
        if not shutil.which('git'): raise ValueError('Install Git first.')
        if git('remote','get-url','origin') not in ALLOWED:raise ValueError('Unexpected origin; use the official ai_os repo.')
        current=validate_sha(git('rev-parse','HEAD'))
        if a.command=='rollback':
            require_clean()
            old=validate_sha(json.loads(marker.read_text(encoding='utf-8'))['commit'])
            git('cat-file','-e',old+'^{commit}')
            git('merge-base','--is-ancestor',old,current)
            print('Rollback source only to '+old+'. Data and installed dependencies are unchanged.')
            if input('Type ROLLBACK to confirm: ')!='ROLLBACK':return 0
            with reserve_port(): git('switch','--detach',old)
            print('Source rolled back. To return: git switch main. Debian installed files require a separate install.sh run.')
            return 0
        git('fetch','--no-tags','origin','main')
        target=validate_sha(git('rev-parse','FETCH_HEAD'))
        print('Local: '+current+'\nRemote: '+target)
        if current==target: print('Already current.');return 0
        if a.command=='check':return 0
        require_clean()
        if git('branch','--show-current')!='main':raise ValueError('Switch to main before updating.')
        git('merge-base','--is-ancestor',current,target)
        git('diff','--check',current,target)
        print('Fast-forward only. Close Core, Voice and Supervisor. Update does not install dependencies or launch code.')
        if input('Type UPDATE to confirm: ')!='UPDATE':return 0
        with reserve_port():
            if os.name=='nt':config_backup(d)
            atomic_json(marker,{'commit':current,'time':dt.datetime.now().isoformat()})
            git('merge','--ff-only',target)
        print('Updated to '+git('rev-parse','HEAD')+'. Review release notes; run setup if dependencies changed.')
        return 0
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print('Update refused/failed:',e);return 1
if __name__=='__main__':raise SystemExit(main())
