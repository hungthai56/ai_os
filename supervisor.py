"""Optional foreground Windows supervisor; restart only children we launched."""
import argparse
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parent
def healthy():
    try:
        with urlopen('http://127.0.0.1:8765/api/health',timeout=2) as r: return r.status==200
    except OSError: return False
def main():
    p=argparse.ArgumentParser();p.add_argument('--voice',action='store_true');args=p.parse_args()
    if healthy(): raise SystemExit('Core already running. Close the old session before launching managed mode.')
    # Do not try to take over any existing listener; no kill by executable name.
    import socket
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1',8765))==0: raise SystemExit('Port 8765 is already occupied.')
    env={**os.environ,'HUNG_DATA':str(Path.home()/'.hung-ai-preview'),'HUNG_CONFIG':str(ROOT/'config.json')}
    jobs={'core':[sys.executable,str(ROOT/'preview.py'),'--no-browser']}
    if args.voice: jobs['voice']=[sys.executable,str(ROOT/'app'/'voice.py')]
    children={};attempts={k:[] for k in jobs}; opened=False
    flags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=='nt' else 0
    try:
        while True:
            for name,cmd in jobs.items():
                if name=='voice' and not healthy(): continue
                child=children.get(name)
                if child is not None and child.poll() is None: continue
                now=time.monotonic();attempts[name]=[t for t in attempts[name] if now-t<120]
                if len(attempts[name])>=3:
                    print(name+' stopped after repeated failures. Review console and restart manually.',flush=True)
                    return
                if child is not None:
                    print(name+' exited '+str(child.returncode)+'; restarting in 3 seconds.',flush=True)
                    time.sleep(3)
                children[name]=subprocess.Popen(cmd,cwd=ROOT,env=env,creationflags=flags)
                attempts[name].append(now)
            if not opened and healthy():
                webbrowser.open('http://127.0.0.1:8765/');opened=True
            time.sleep(2)
    except KeyboardInterrupt: print('Stopping Hung AI...',flush=True)
    finally:
        for child in reversed(list(children.values())):
            if child.poll() is None: child.terminate()
        for child in children.values():
            try: child.wait(timeout=5)
            except subprocess.TimeoutExpired: child.kill();child.wait()
if __name__=='__main__': main()
