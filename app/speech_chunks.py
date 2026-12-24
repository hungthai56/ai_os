"""Shared low-latency sentence segmentation, preserving words across deltas."""
import re

def split_sentence(buffer,final=False):
    out=[]
    while buffer:
        # Require whitespace after punctuation unless flushing, so a number like
        # 16.10 or a domain split across tokens is not prematurely spoken.
        m=re.search(r'[.!?…](?=\s)|\n',buffer)
        if m:end=m.end()
        elif final and re.search(r'[.!?…]$',buffer):end=len(buffer)
        elif len(buffer)>=170:
            end=buffer.rfind(' ',0,170)
            if end<50:end=170
        elif final:end=len(buffer)
        else:break
        chunk=buffer[:end].strip();buffer=buffer[end:].lstrip()
        if chunk:out.append(chunk)
    return out,buffer

class StreamSpeech:
    """Non-blocking bounded producer. Cancel pending parts when user mutes."""
    def __init__(self,queue):
        self.queue=queue;self.generation=queue.generation();self.buffer='';self.total=0
    def feed(self,delta):
        if self.total>=6000:return
        delta=delta[:6000-self.total];self.total+=len(delta)
        self.buffer+=delta
        parts,self.buffer=split_sentence(self.buffer)
        for part in parts:self.queue.put_part(part,self.generation)
    def finish(self):
        parts,self.buffer=split_sentence(self.buffer,True)
        for part in parts:self.queue.put_part(part,self.generation)
