"""Bounded ephemeral playback queue. Streaming parts do not evict one another."""
from collections import deque
import threading
import time

class SpeakerQueue:
    def __init__(self,enabled=False):
        self.enabled=enabled is True
        self.lock=threading.Lock()
        self.items=deque()
        self.epoch=0
    def generation(self):
        with self.lock:return self.epoch
    def put(self,text,preview=False):
        if not self.enabled or not isinstance(text,str) or not text.strip():return False
        with self.lock:
            # Preserve three ordinary pending replies, never evict stream chunks.
            normal=[i for i,item in enumerate(self.items) if not item[3]]
            if len(normal)>=3:del self.items[normal[0]]
            if len(self.items)>=64:return False
            self.items.append((time.monotonic(),text.strip()[:6000],preview is True,False))
        return True
    def put_part(self,text,generation):
        if not self.enabled or not isinstance(text,str) or not text.strip():return False
        with self.lock:
            if generation!=self.epoch or len(self.items)>=64:return False
            self.items.append((time.monotonic(),text.strip()[:6000],False,True))
            return True
    def take_item(self):
        if not self.enabled:return {'text':None,'preview':False}
        with self.lock:
            while self.items:
                stamp,text,preview,streaming=self.items.popleft()
                if time.monotonic()-stamp<=(300 if streaming else 90):return {'text':text,'preview':preview}
        return {'text':None,'preview':False}
    def take(self):
        return self.take_item()['text']
    def clear(self):
        with self.lock:self.items.clear();self.epoch+=1
