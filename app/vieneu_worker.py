"""Isolated optional Nano SDK. Only fixed sample is used during download."""
import base64
from contextlib import redirect_stdout
import io
import json
import sys
import wave
from voice_presets import NANO_VOICES

def main():
    warm='--warmup' in sys.argv
    request={'text':'Xin chào, tôi là Hùng AI.','speed':1} if warm else json.load(sys.stdin)
    text=request['text']
    if not isinstance(text,str) or not 0<len(text)<=1200:raise ValueError('Invalid text length')
    with redirect_stdout(sys.stderr):
        import numpy as np
        from vieneu import Vieneu
        tts=Vieneu(mode='v3nano')
        voice=request.get('voice','Ái Hân')
        if voice not in NANO_VOICES.values():raise ValueError('Unknown Nano voice')
        # Higher quality for conversational/storytelling presets; original preset stays fast.
        steps=16 if voice in ('Trúc Ly','Mỹ Duyên') else 8
        audio=tts.infer(text,voice=voice,steps=steps,sway=-1 if steps==8 else 0,speed=float(request.get('speed',1)))
        samples=np.asarray(audio,dtype=np.float32).reshape(-1)
        if not samples.size or not np.isfinite(samples).all():raise ValueError('Invalid audio')
        pcm=(np.clip(samples,-1,1)*32767).astype('<i2')
        buf=io.BytesIO()
        with wave.open(buf,'wb') as wav:
            wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(24000);wav.writeframes(pcm.tobytes())
    if warm: print('VieNeu Nano model ready.')
    else: print(base64.b64encode(buf.getvalue()).decode('ascii'))
if __name__=='__main__':main()
