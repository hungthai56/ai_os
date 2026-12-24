"""Bounded, ephemeral playback queue. Only enabled in explicit speaker mode."""
from collections import deque
import threading
import time

class SpeakerQueue:
    def __init__(self,enabled=False):
        self.enabled=enabled is True
        self.lock=threading.Lock()
        self.items=deque(maxlen=3)
    def put(self,text):
        if not self.enabled or not isinstance(text,str) or not text.strip():return False
        with self.lock:
            self.items.append((time.monotonic(),text.strip()[:6000]))
        return True
    def take(self):
        if not self.enabled:return None
        with self.lock:
            while self.items:
                stamp,text=self.items.popleft()
                if time.monotonic()-stamp<=90:return text
        return None
    def clear(self):
        with self.lock:self.items.clear()
