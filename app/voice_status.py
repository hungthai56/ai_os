"""Local heartbeat: status only, never record transcripts or audio."""
import threading
import time
STATES={'starting','standby','listening','transcribing','thinking','speaking','followup','error','offline'}
class VoiceStatus:
    def __init__(self):
        self.lock=threading.Lock(); self.state='offline'; self.updated=None
    def update(self,state):
        if not isinstance(state,str) or state not in STATES: return False
        with self.lock: self.state=state; self.updated=time.monotonic()
        return True
    def snapshot(self):
        with self.lock:
            age=None if self.updated is None else max(0,time.monotonic()-self.updated)
            state='offline' if age is None or age>12 else self.state
            return {'state':state,'online':state!='offline','age_s':None if age is None else round(age,1)}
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
