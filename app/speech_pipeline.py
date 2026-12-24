"""Bounded sentence queue: speech playback overlaps stream reception."""
import queue
import threading

def play_stream(deltas,speak,split,on_first=None):
    q=queue.Queue(maxsize=3); stopped=threading.Event(); errors=[]; sentinel=object()
    def worker():
        first=True
        try:
            while not stopped.is_set():
                try: item=q.get(timeout=.1)
                except queue.Empty: continue
                if item is sentinel: return
                if first:
                    first=False
                    if on_first: on_first()
                speak(item)
        except Exception as exc:
            errors.append(exc); stopped.set()
    t=threading.Thread(target=worker,daemon=True,name='hung-voice-playback')
    t.start()
    def put(item):
        while not stopped.is_set():
            try: q.put(item,timeout=.1); return
            except queue.Full: continue
        if errors: raise errors[0]
        raise OSError('Playback stopped')
    buf=''
    try:
        for delta in deltas:
            if errors: raise errors[0]
            buf+=delta
            chunks,buf=split(buf)
            for chunk in chunks: put(chunk)
        chunks,_=split(buf,True)
        for chunk in chunks: put(chunk)
        put(sentinel)
        while t.is_alive(): t.join(.1)
        if errors: raise errors[0]
    finally:
        stopped.set()
        if hasattr(deltas,'close'): deltas.close()
        # Never start a second microphone/voice cycle while audio is still playing.
        while t.is_alive(): t.join(.1)
