"""Optional TTS backends. No implicit voice substitution, explicit online consent."""
import asyncio
import base64
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
import wave

from voice_presets import ENGINES,NANO_VOICES
from nano_process import NanoProcess
STYLES={
    'sweet':'Diễn đạt nhẹ nhàng, ấm áp, tự nhiên như đang trò chuyện; không nịnh, không dùng emoji hoặc ký hiệu phức tạp.',
    'friendly':'Diễn đạt thân thiện, vui vẻ, tự nhiên; dùng câu ngắn dễ nghe.',
    'professional':'Diễn đạt lịch sự, chuyên nghiệp, rõ ràng.',
    'calm':'Diễn đạt điềm tĩnh, ngắn gọn, trầm ấm.',
}
SAMPLE='Chào bạn! Hôm nay bạn thế nào rồi? Tôi là Hùng AI. Tôi luôn sẵn sàng giúp bạn nhé.'
EDGE_VOICES={'hoaimy':'vi-VN-HoaiMyNeural','namminh':'vi-VN-NamMinhNeural'}

def clean(text):
    # Preserve meaning, remove markup and URLs that are awkward to read aloud.
    text=re.sub(r'\[([^\]\n]+)\]\(https?://[^)\s]+\)',r'\1',text)
    text=re.sub(r'https?://[^\s<>]+',' liên kết ',text)
    text=re.sub(r'(?m)^\s*(?:#{1,6}|[-*])\s+','',text)
    text=re.sub(r'[*#_~\x60]+','',text)
    text=re.sub(r'[\U0001F300-\U0001FAFF\uFE0F\u200D]','',text)
    return re.sub(r'\s+',' ',text).strip()

def chunks(text,limit=420):
    text=clean(text)
    while text:
        if len(text)<=limit:yield text;return
        cut=max(text.rfind(c,0,limit+1) for c in ('. ','! ','? ','; ',': '))
        if cut>=limit//3:cut+=1
        else:
            cut=text.rfind(' ',0,limit+1)
            if cut<=0:cut=limit
        yield text[:cut].strip();text=text[cut:].lstrip()

async def edge_bytes(text,voice,speed):
    import edge_tts
    data=bytearray()
    rate=f'{round((speed-1)*100):+d}%'
    async def collect():
        async for part in edge_tts.Communicate(text,voice,rate=rate).stream():
            if part['type']=='audio':
                data.extend(part['data'])
                if len(data)>8*1024*1024:raise ValueError('Audio response too large')
    await asyncio.wait_for(collect(),timeout=45)
    if not data:raise ValueError('No audio returned')
    return bytes(data)

def decode_mp3(data,np):
    import av
    frames=[]
    with av.open(io.BytesIO(data),format='mp3') as container:
        conv=av.AudioResampler(format='s16',layout='mono',rate=24000)
        for frame in container.decode(audio=0):
            for f in conv.resample(frame):frames.append(f.to_ndarray().reshape(-1))
        for f in conv.resample(None):frames.append(f.to_ndarray().reshape(-1))
    if not frames:raise ValueError('Empty decoded audio')
    return np.concatenate(frames),24000

def read_wav(data,np):
    with wave.open(io.BytesIO(data),'rb') as wav:
        if wav.getsampwidth()!=2 or wav.getnchannels()!=1:raise ValueError('Expected mono PCM16 WAV')
        return np.frombuffer(wav.readframes(wav.getnframes()),dtype=np.int16),wav.getframerate()

class VoiceUnavailable(ValueError):
    pass

def failure_code(exc,engine):
    if isinstance(exc,ModuleNotFoundError):return 'missing_dependencies'
    if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)):return 'timeout'
    if engine in NANO_VOICES:return 'nano_setup'
    return 'online_unavailable'

class NaturalVoice:
    def __init__(self,cfg,data,np,log=print):
        self.data=Path(data);self.np=np;self.log=log;self.piper=None
        self.engine=None;self.speed=1.;self.consent=False;self.nano_worker=None
        self.failed=False;self.retry_after=0;self.actual=None;self.reason=''
        self.configure(cfg)
    def configure(self,cfg):
        engine=cfg.get('tts_engine','piper')
        speed=max(.7,min(1.4,float(cfg.get('tts_speed',1))))
        consent=cfg.get('tts_online_consent') is True
        if engine not in ENGINES:raise VoiceUnavailable('Invalid voice engine')
        if (engine,speed,consent)!=(self.engine,self.speed,self.consent):
            if engine not in NANO_VOICES:self.close()
            self.engine=engine;self.speed=speed;self.consent=consent
            self.failed=False;self.retry_after=0;self.actual=None;self.reason=''
            self.log('TTS selected: '+engine)
    def status(self):
        return {'requested':self.engine,'actual':self.actual,'reason':self.reason}
    def unavailable(self,reason):
        self.reason=reason
        self.actual=None
        raise VoiceUnavailable('Selected voice unavailable: '+reason)
    def local(self,text):
        if self.piper is None:
            from piper import PiperVoice
            self.piper=PiperVoice.load(str(self.data/'models'/'vi_VN-vais1000-medium.onnx'))
        buf=io.BytesIO()
        with wave.open(buf,'wb') as wav:
            from piper import SynthesisConfig
            self.piper.synthesize_wav(text,wav,syn_config=SynthesisConfig(length_scale=1/self.speed))
        return read_wav(buf.getvalue(),self.np)
    def nano(self,text):
        root=Path(__file__).resolve().parents[1]
        python=Path(os.environ['HUNG_VIENEU_PYTHON']) if os.environ.get('HUNG_VIENEU_PYTHON') else root/'.venv-vieneu'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        if not python.is_file():raise ValueError('Run SETUP-VIENEU-WINDOWS.cmd first')
        if self.nano_worker is None:self.nano_worker=NanoProcess(python,Path(__file__).with_name('vieneu_worker.py'))
        encoded=self.nano_worker.synthesize(text,NANO_VOICES[self.engine],self.speed)
        return read_wav(base64.b64decode(encoded,validate=True),self.np)
    def release_idle(self):
        if self.nano_worker:self.nano_worker.release_idle()
    def close(self):
        if self.nano_worker:self.nano_worker.close();self.nano_worker=None
    def synthesize(self,text,strict=False):
        self.actual=None
        if self.engine=='piper':
            result=self.local(text);self.actual='piper';self.reason='';return result
        if self.engine in EDGE_VOICES and not self.consent:
            return self.unavailable('consent_required')
        if self.failed and not strict and time.monotonic()<self.retry_after:
            return self.unavailable(self.reason or 'online_unavailable')
        try:
            if self.engine in EDGE_VOICES:
                result=decode_mp3(asyncio.run(edge_bytes(text,EDGE_VOICES[self.engine],self.speed)),self.np)
            elif self.engine in NANO_VOICES:result=self.nano(text)
            else:raise VoiceUnavailable('Unknown voice')
        except Exception as exc:
            self.failed=True;self.retry_after=time.monotonic()+30
            reason=failure_code(exc,self.engine)
            self.log('TTS '+self.engine+' failed: '+type(exc).__name__+' ('+reason+')')
            return self.unavailable(reason)
        self.failed=False;self.retry_after=0;self.reason='';self.actual=self.engine
        return result
