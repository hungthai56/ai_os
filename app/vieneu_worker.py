"""Isolated Nano SDK: one model per session, fixed sample for setup."""
import base64
from contextlib import redirect_stdout
import io
import json
import sys
import wave
from voice_presets import NANO_VOICES

def synthesize(tts,np,request):
    text=request['text'];voice=request.get('voice','Ái Hân');speed=float(request.get('speed',1))
    if not isinstance(text,str) or not 0<len(text)<=1200 or voice not in NANO_VOICES.values() or not .7<=speed<=1.4:
        raise ValueError('Invalid synthesis request')
    steps=16 if voice in ('Trúc Ly','Mỹ Duyên') else 8
    audio=tts.infer(text,voice=voice,steps=steps,sway=-1 if steps==8 else 0,speed=speed)
    samples=np.asarray(audio,dtype=np.float32).reshape(-1)
    if not samples.size or not np.isfinite(samples).all():raise ValueError('Invalid audio')
    pcm=(np.clip(samples,-1,1)*32767).astype('<i2')
    buf=io.BytesIO()
    with wave.open(buf,'wb') as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(24000);wav.writeframes(pcm.tobytes())
    return base64.b64encode(buf.getvalue()).decode('ascii')

def main():
    warm='--warmup' in sys.argv;serve='--serve' in sys.argv
    with redirect_stdout(sys.stderr):
        import numpy as np
        from vieneu import Vieneu
        tts=Vieneu(mode='v3nano')
    if serve:
        for line in sys.stdin:
            try:
                with redirect_stdout(sys.stderr):result=synthesize(tts,np,json.loads(line))
                print(json.dumps({'wav':result}),flush=True)
            except Exception as exc:print(json.dumps({'error':type(exc).__name__}),flush=True)
    else:
        request={'text':'Xin chào, tôi là Hùng AI.','speed':1} if warm else json.load(sys.stdin)
        with redirect_stdout(sys.stderr):result=synthesize(tts,np,request)
        print('VieNeu Nano model ready.' if warm else result)
if __name__=='__main__':main()
