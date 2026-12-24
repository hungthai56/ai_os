"""Voice dependencies and local model files; no microphone, no network."""
import argparse
import importlib
import os
import sys
from pathlib import Path

def check(data,imports=True,models=True,speaker_only=False):
    issues=[]
    if imports:
        modules=('numpy','sounddevice','piper') if speaker_only else ('numpy','sounddevice','faster_whisper','piper')
        for name in modules:
            try: importlib.import_module(name)
            except Exception as exc: issues.append(name+': '+type(exc).__name__+': '+str(exc))
    if models:
        root=Path(data)/'models'
        files=('vi_VN-vais1000-medium.onnx','vi_VN-vais1000-medium.onnx.json')
        if not speaker_only:files=('whisper/model.bin','whisper/config.json','whisper/tokenizer.json')+files
        for name in files:
            path=root/name
            try:
                if not path.is_file() or path.stat().st_size==0:issues.append('Missing model: '+name)
            except OSError:issues.append('Cannot read model: '+name)
    return issues

def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group()
    group.add_argument('--imports-only',action='store_true')
    group.add_argument('--models-only',action='store_true')
    p.add_argument('--speaker-only',action='store_true')
    a=p.parse_args()
    data=os.environ.get('HUNG_DATA',str(Path.home()/'.hung-ai-preview') if os.name=='nt' else '/var/lib/hung-ai')
    issues=check(data,imports=not a.models_only,models=not a.imports_only,speaker_only=a.speaker_only)
    if issues:
        for issue in issues:print(issue,flush=True)
        print('Voice not ready. Windows: run REPAIR-VOICE-WINDOWS.cmd. Debian: run setup-voice.sh.',flush=True)
        return 2
    print('Voice dependencies and requested model checks passed.',flush=True)
    return 0
if __name__=='__main__':sys.exit(main())
