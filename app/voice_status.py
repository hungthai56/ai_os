"""Local heartbeat: status only, never record transcripts or audio."""
import threading
import time
from voice_presets import ENGINES
TTS_ENGINES=set(ENGINES)
TTS_REASONS={'','consent_required','missing_dependencies','timeout','nano_setup','online_unavailable','playback_error','config_error','synthesis_error'}
STATES={'starting','standby','listening','transcribing','thinking','speaking','followup','error','offline'}
class VoiceStatus:
    def __init__(self):
        self.lock=threading.Lock(); self.state='offline'; self.updated=None; self.tts=None
    def update(self,state):
        if not isinstance(state,str) or state not in STATES: return False
        with self.lock: self.state=state; self.updated=time.monotonic()
        return True
    def update_tts(self,data):
        if not isinstance(data,dict):return False
        requested,actual,reason=data.get('requested'),data.get('actual'),data.get('reason')
        if not isinstance(requested,str) or requested not in TTS_ENGINES or (actual is not None and (not isinstance(actual,str) or actual not in TTS_ENGINES)) or not isinstance(reason,str) or reason not in TTS_REASONS:return False
        with self.lock:self.tts={'requested':requested,'actual':actual,'reason':reason}
        return True
    def snapshot(self):
        with self.lock:
            age=None if self.updated is None else max(0,time.monotonic()-self.updated)
            state='offline' if age is None or age>12 else self.state
            return {'state':state,'online':state!='offline','age_s':None if age is None else round(age,1),'tts':dict(self.tts) if self.tts and state!='offline' else None}
class VoiceReporter:
    def __init__(self,send):
        self.send=send; self.lock=threading.Lock(); self.state='starting'
        self.stop=threading.Event(); self.changed=threading.Event()
        self.thread=threading.Thread(target=self.run,daemon=True,name='voice-heartbeat')
        self.thread.start()
    def mark(self,state):
        if state not in STATES: return
        with self.lock: self.state=state
        self.changed.set()
    def run(self):
        while not self.stop.is_set():
            self.changed.clear()
            with self.lock: state=self.state
            try: self.send(state)
            except (OSError,ValueError,KeyError): pass
            self.changed.wait(3)
    def close(self):
        self.stop.set(); self.changed.set(); self.thread.join(2)
        try: self.send('offline')
        except (OSError,ValueError,KeyError): pass
