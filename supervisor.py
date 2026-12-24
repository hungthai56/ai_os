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
def voice_preflight(env,speaker_only=False):
    try:
        cmd=[sys.executable,str(ROOT/'app'/'voice_check.py')]
        if speaker_only:cmd.append('--speaker-only')
        result=subprocess.run(cmd,cwd=ROOT,env=env,timeout=90)
        return result.returncode==0
    except (OSError,subprocess.TimeoutExpired) as exc:
        print('Voice preflight failed: '+str(exc),flush=True)
        return False

def failure_action(name):
    return 'disable' if name=='voice' else 'stop'

def main():
    p=argparse.ArgumentParser();mode=p.add_mutually_exclusive_group();mode.add_argument('--voice',action='store_true');mode.add_argument('--speaker-only',action='store_true');args=p.parse_args()
    if healthy(): raise SystemExit('Core already running. Close the old session before launching managed mode.')
    # Do not try to take over any existing listener; no kill by executable name.
    import socket
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1',8765))==0: raise SystemExit('Port 8765 is already occupied.')
    env={**os.environ,'HUNG_DATA':str(Path.home()/'.hung-ai-preview'),'HUNG_CONFIG':str(ROOT/'config.json')}
    env['HUNG_SPEAKER_ONLY']='0'
    env['HUNG_VOICE_ENABLED']='0'
    jobs={'core':[sys.executable,str(ROOT/'preview.py'),'--no-browser']}
    if args.voice or args.speaker_only:
        if voice_preflight(env,args.speaker_only):
            jobs['voice']=[sys.executable,str(ROOT/'app'/'voice.py')]
            env['HUNG_VOICE_ENABLED']='1'
            if args.speaker_only:
                jobs['voice'].append('--speaker-only')
                env['HUNG_SPEAKER_ONLY']='1'
        else: print('Voice unavailable. Run REPAIR-VOICE-WINDOWS.cmd, then restart. Core will remain available without microphone.',flush=True)
    children={};attempts={k:[] for k in jobs}; opened=False
    flags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=='nt' else 0
    try:
        while True:
            for name,cmd in list(jobs.items()):
                if name=='voice' and not healthy(): continue
                child=children.get(name)
                if child is not None and child.poll() is None: continue
                if name=='voice' and child is not None and child.returncode==2:
                    jobs.pop(name)
                    print('Voice configuration unavailable. Core remains available; run AUDIO-DEVICES.cmd and check Windows Sound settings.',flush=True)
                    continue
                now=time.monotonic();attempts[name]=[t for t in attempts[name] if now-t<120]
                if len(attempts[name])>=3:
                    print(name+' stopped after repeated failures. Review console and restart manually.',flush=True)
                    if failure_action(name)=='disable':
                        jobs.pop(name)
                        print('Core remains available at http://127.0.0.1:8765. Repair Voice and restart when ready.',flush=True)
                        continue
                    return
                if child is not None:
                    print(name+' exited '+str(child.returncode)+'; restarting in 3 seconds.',flush=True)
                    time.sleep(3)
                try: children[name]=subprocess.Popen(cmd,cwd=ROOT,env=env,creationflags=flags)
                except OSError as exc:
                    print(name+' failed to start: '+str(exc),flush=True)
                    if failure_action(name)=='disable':
                        jobs.pop(name)
                        print('Core remains available; repair Voice and restart.',flush=True)
                        continue
                    return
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
