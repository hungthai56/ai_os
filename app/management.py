"""Local settings, consistent backups and privacy-preserving diagnostics."""
from contextlib import closing
import datetime as dt
import json
import math
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from voice_presets import ENGINES
from pathlib import Path

DEFAULTS={'input_device':None,'output_device':None,'camera_index':0,'voice_threshold':0.015,'stt_threads':2,'followup_seconds':20,'voice_silence_ms':650,'save_history':True,'adaptive_performance':True,'desktop_actions':False,'media_actions':True,'tts_engine':'piper','tts_speed':1.0,'tts_style':'sweet','tts_online_consent':False}
TTS_KEYS=('tts_engine','tts_speed','tts_style','tts_online_consent')
def validate(values):
    if not isinstance(values,dict) or set(values)-set(DEFAULTS): raise ValueError('Thiết lập không được hỗ trợ.')
    for k,v in values.items():
        if k in ('save_history','adaptive_performance','desktop_actions','media_actions','tts_online_consent'):
            if type(v) is not bool: raise ValueError(k+' phải là boolean.')
        elif k in ('input_device','output_device'):
            if v is not None and (type(v) is not int or not 0<=v<=255): raise ValueError(k+' không hợp lệ.')
        elif k=='tts_engine':
            if v not in ENGINES:raise ValueError('Giọng không hợp lệ.')
        elif k=='tts_style':
            if v not in ('sweet','friendly','professional','calm'):raise ValueError('Phong cách không hợp lệ.')
        elif k=='tts_speed':
            if type(v) not in (int,float) or not math.isfinite(v) or not .7<=v<=1.4:raise ValueError('Tốc độ không hợp lệ.')
        elif k=='voice_threshold':
            if type(v) not in (int,float) or not math.isfinite(v) or not 0.001<=v<=0.2: raise ValueError('Ngưỡng microphone từ 0.001 đến 0.2.')
        else:
            low,high={'camera_index':(0,9),'stt_threads':(1,4),'followup_seconds':(3,60),'voice_silence_ms':(360,1800)}[k]
            if type(v) is not int or not low<=v<=high: raise ValueError(k+' ngoài giới hạn.')
    return dict(values)

def read_overrides(directory):
    p=Path(directory)/'local-settings.json'
    if not p.exists(): return {}
    return validate(json.loads(p.read_text(encoding='utf-8')))

def merged_config(cfg,directory):
    return {**cfg,**read_overrides(directory)}

def atomic_json(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.settings-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as out:
            json.dump(data,out,ensure_ascii=False,indent=2); out.flush(); os.fsync(out.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)

class Management:
    def __init__(self,directory,cfg,db):
        self.directory=Path(directory); self.db=Path(db); self.cfg=dict(cfg)
        self.lock=threading.RLock(); self.events=[]
        self.backups=self.directory/'backups'
    def event(self,code,ok=True):
        with self.lock:
            self.events.append({'time':int(time.time()),'code':code,'ok':bool(ok)})
            self.events=self.events[-60:]
    def settings(self):
        with self.lock:
            active={k:self.cfg.get(k,v) for k,v in DEFAULTS.items()}
            saved={**active,**read_overrides(self.directory)}
            return {'active':active,'saved':saved,'restart_required':saved!=active}
    def save(self,values):
        try:
            values=validate(values)
            with self.lock:
                current=read_overrides(self.directory); current.update(values)
                atomic_json(self.directory/'local-settings.json',current)
                # Voice reloads saved TTS settings for every utterance; other settings still require restart.
                self.cfg.update({k:v for k,v in values.items() if k in TTS_KEYS})
                self.event('settings_saved')
                return {'ok':True,**self.settings()}
        except (OSError,ValueError,TypeError):
            self.event('settings_failed',False)
            return {'ok':False,'error':'Thiết lập không hợp lệ hoặc không ghi được.'}
    def backup(self):
        with self.lock:
            path=None
            try:
                self.backups.mkdir(mode=0o700,exist_ok=True)
                if len(list(self.backups.glob('hung-ai-*.sqlite3')))>=30:
                    return {'ok':False,'error':'Đã có 30 bản sao lưu. Hãy chuyển các bản cũ sang nơi lưu trữ khác.'}
                name='hung-ai-'+dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]+'.sqlite3'
                path=self.backups/name
                fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
                src=sqlite3.connect(self.db,timeout=10); dst=None
                try:
                    dst=sqlite3.connect(path,timeout=10)
                    src.backup(dst)
                    if dst.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise sqlite3.DatabaseError('backup verification')
                finally:
                    if dst is not None: dst.close()
                    src.close()
                self.event('backup_created')
                return {'ok':True,'name':name,'size':path.stat().st_size}
            except (OSError,sqlite3.Error):
                if path is not None: path.unlink(missing_ok=True)
                self.event('backup_failed',False)
                return {'ok':False,'error':'Không tạo được bản sao lưu.'}
    def list_backups(self):
        with self.lock:
            try:
                return [{'name':p.name,'size':p.stat().st_size} for p in sorted(self.backups.glob('hung-ai-*.sqlite3'),reverse=True) if p.is_file() and not p.is_symlink()]
            except OSError: return []
    def backup_path(self,name):
        import re
        if not isinstance(name,str) or not re.fullmatch(r'hung-ai-\d{8}-\d{6}-[a-f0-9]{8}\.sqlite3',name): return None
        p=self.backups/name
        return p if p.is_file() and not p.is_symlink() else None
    def audio(self):
        if sys.platform.startswith('linux') and os.environ.get('HUNG_AUDIO_BRIDGE')=='1':
            from linux_audio import request
            from audio_probe import alsa_probe
            try:
                result=request({'op':'probe'})
                self.event('audio_probe',True)
                return result
            except (OSError,ValueError,KeyError):
                result=alsa_probe()
                result['note']='Phiên âm thanh PipeWire chưa sẵn sàng. '+result.get('note','')
                self.event('audio_probe',False)
                return result
        candidates=(self.directory/'runtime/voice/bin/python',Path('/opt/hung-ai/venv/bin/python'))
        py=next((p for p in candidates if p.is_file()),None) if os.name!='nt' else None
        args=[str(py) if py else sys.executable,str(Path(__file__).with_name('audio_probe.py'))]
        try:
            p=subprocess.run(args,capture_output=True,encoding='utf-8',errors='replace',timeout=10,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
            if p.returncode: raise ValueError('probe failed')
            result=json.loads(p.stdout)
            if not isinstance(result,dict): raise ValueError('invalid probe')
            self.event('audio_probe',result.get('ok',False))
            return result
        except (OSError,ValueError,subprocess.TimeoutExpired):
            self.event('audio_probe',False)
            return {'ok':False,'error':'Không đọc được thiết bị âm thanh. Kiểm tra cài đặt Voice.'}
    def diagnostics(self):
        with self.lock:
            counts={}
            try:
                with closing(sqlite3.connect(self.db,timeout=3)) as c:
                    for table in ('notes','history','reminders'):
                        counts[table]=c.execute('SELECT count(*) FROM '+table).fetchone()[0]
                size=self.db.stat().st_size
            except (OSError,sqlite3.Error): size=None
            return {'database_bytes':size,'counts':counts,'backups':self.list_backups(),'events':list(self.events),'backup_directory':str(self.backups)}
