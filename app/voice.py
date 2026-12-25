#!/usr/bin/env python3
"""Offline half-duplex voice with streamed sentence playback."""
import argparse, atexit, collections, io, json, os, re, time, wave, logging, unicodedata
from pathlib import Path
from urllib.request import Request, urlopen
from core import config,norm,local_json
from speech_pipeline import play_stream
from speech_chunks import split_sentence
from voice_status import VoiceReporter
from audio_devices import AudioConfigurationError, select, resample
from natural_voice import NaturalVoice, chunks, SAMPLE

BASE='http://127.0.0.1:8765'
WAKE=re.compile(r'\b(?:hey\s+)?hung\s*(?:ai|a i|ay)(?:\s+oi)?\b')
def wake_command(text):
    text=unicodedata.normalize('NFC',text)
    m=WAKE.search(norm(text))
    return None if not m else text[m.end():].strip(' ,.!?:;-')

def stream_chat(text):
    req=Request(BASE+'/api/stream',data=json.dumps({'text':text,'speak':False}).encode(),headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=190) as response:
        done=False
        for line in response:
            event=json.loads(line)
            if 'delta' in event: yield event['delta']
            if event.get('done'): done=True; break
        if not done: raise OSError('Chat stream interrupted')

class ReminderSpeaker:
    """Poll due reminders in both audio modes; acknowledge only after playback."""
    def __init__(self):
        self.next_poll=0;self.retry={}
    def poll(self,speak,reporter):
        now=time.monotonic()
        if now<self.next_poll:return
        self.next_poll=now+1
        for r in local_json(BASE+'/api/reminders',timeout=2):
            if now<self.retry.get(r['id'],0):continue
            try:
                reporter.mark('speaking');speak('Nhắc việc: '+r['text'])
                local_json(BASE+'/api/ack',{'id':r['id']},timeout=2)
                self.retry.pop(r['id'],None);reporter.mark('standby')
            except (OSError,ValueError,RuntimeError):
                self.retry[r['id']]=time.monotonic()+30
                reporter.mark('error')
                print('Reminder audio failed; reminder remains pending.',flush=True)
        # Bounded retry tracking; IDs no longer due are removed on next poll.
        if len(self.retry)>100:self.retry={k:v for k,v in self.retry.items() if v>now}

def play_queued(speak,reporter,preview=None):
    item=local_json(BASE+'/api/speaker/take',{},timeout=2)
    text=item.get('text')
    if not isinstance(text,str) or not text.strip():return False
    reporter.mark('speaking')
    if item.get('preview') is True and preview is not None:preview(text)
    else:speak(text)
    reporter.mark('standby')
    return True

def run_speaker(speak,reporter,preview=None,reminders=False,on_idle=None):
    """Never opens input or loads Whisper. Consume streamed sentences as available."""
    alerts=ReminderSpeaker()
    reporter.mark('standby')
    while True:
        try:
            if reminders:alerts.poll(speak,reporter)
            if not play_queued(speak,reporter,preview):
                if on_idle:on_idle()
                time.sleep(.15)
        except (OSError,ValueError,RuntimeError) as exc:
            print('Speaker error: '+str(exc),flush=True)
            reporter.mark('error')
            time.sleep(2)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--devices',action='store_true'); p.add_argument('--test-speaker',action='store_true'); p.add_argument('--speaker-only',action='store_true'); a=p.parse_args()
    bridge=a.speaker_only and os.environ.get('HUNG_AUDIO_BRIDGE')=='1' and os.name!='nt'
    try:
        import numpy as np
        if not bridge:import sounddevice as sd
        else:from linux_audio import play as desktop_play
    except (ImportError,OSError) as exc:
        raise SystemExit('Voice dependencies unavailable: '+str(exc)+'. '+('Run REPAIR-VOICE-WINDOWS.cmd.' if os.name=='nt' else 'Run Linux voice setup.')) from None
    if a.devices:
        from audio_probe import main as probe
        probe(); return
    cfg=config(); data=Path(os.environ.get('HUNG_DATA','/var/lib/hung-ai')); rate=16000; block=480
    mic=cfg.get('input_device'); speaker=cfg.get('output_device'); threshold=float(cfg.get('voice_threshold',0.015)); threads=int(cfg.get('stt_threads',2))
    followup=max(3,min(60,int(cfg.get('followup_seconds',20))))
    silence_blocks=max(12,min(60,int(cfg.get('voice_silence_ms',650))//30))
    # Select endpoints before loading the larger models.
    try:
        if not (a.test_speaker or a.speaker_only):
            input_info=select(sd,'input',mic,16000)
            mic=input_info['index']; rate=input_info['selected_rate']; block=max(1,round(rate*.03))
            print(f"Microphone: [{mic}] {input_info['name']} ({rate} Hz, {input_info['channels']} ch)",flush=True)
        voice_config=json.loads((data/'models'/'vi_VN-vais1000-medium.onnx.json').read_text(encoding='utf-8'))
        if bridge:
            print('Speaker: Linux PipeWire desktop default output',flush=True)
        else:
            output_info=select(sd,'output',speaker,int(voice_config.get('audio',{}).get('sample_rate',22050)))
            speaker=output_info['index']
            print(f"Speaker: [{speaker}] {output_info['name']} ({output_info['selected_rate']} Hz, {output_info['channels']} ch)",flush=True)
    except (AudioConfigurationError,OSError,ValueError) as exc:
        print('AUDIO CONFIGURATION ERROR: '+str(exc),flush=True)
        print('Core can still be used with the keyboard. '+('Run AUDIO-DEVICES.cmd.' if os.name=='nt' else 'Check Linux audio devices / Hung AI hardware diagnostics.'),flush=True)
        raise SystemExit(2) from None
    tts=NaturalVoice(cfg,data,np,log=lambda msg:print(msg,flush=True))
    atexit.register(tts.close)
    print('TTS engine: '+str(tts.engine)+' (voice locked; no automatic substitution)',flush=True)
    def publish_tts():
        status=tts.status()
        print('TTS status: '+json.dumps(status,ensure_ascii=True),flush=True)
        if not a.test_speaker:
            try:local_json(BASE+'/api/voice/tts',status,timeout=2)
            except (OSError,ValueError):pass
    def speak(text,strict=False):
        for chunk in chunks(text):
            # Re-read the atomic settings file before sending any text to a backend.
            try:tts.configure(config())
            except (OSError,ValueError,TypeError):
                tts.actual=None;tts.reason='config_error';publish_tts()
                raise ValueError('Cannot reload voice settings') from None
            try:audio,source_rate=tts.synthesize(chunk,strict=strict)
            except Exception:
                if not tts.reason:tts.reason='synthesis_error'
                publish_tts();raise ValueError('Voice synthesis failed: '+tts.reason) from None
            try:
                if bridge:
                    desktop_play(np.asarray(audio,dtype='<i2').tobytes(),source_rate)
                else:
                    audio=resample(audio,source_rate,output_info['selected_rate'],np)
                    if output_info['channels']==2:audio=np.repeat(audio[:,None],2,axis=1)
                    sd.play(audio,output_info['selected_rate'],device=speaker,blocking=True)
            except Exception:
                tts.actual=None;tts.reason='playback_error';publish_tts()
                raise ValueError('Audio playback failed') from None
            publish_tts()
    if a.test_speaker:
        try:speak(SAMPLE,strict=True)
        except ValueError as exc:raise SystemExit(str(exc)) from None
        return
    reporter=VoiceReporter(lambda state:local_json(BASE+'/api/voice/status',{'state':state},timeout=1))
    atexit.register(reporter.close)
    if a.speaker_only:
        print('READY — speaker only, microphone disabled. Type in the Hung AI interface.',flush=True)
        run_speaker(speak,reporter,preview=lambda text:speak(text,strict=True),reminders=True,on_idle=tts.release_idle)
        return
    from faster_whisper import WhisperModel
    model=WhisperModel(str(data/'models'/'whisper'),device='cpu',compute_type='int8',cpu_threads=threads)
    def record(wait):
        pre=collections.deque(maxlen=10); frames=[]; quiet=0; started=False; begin=time.monotonic(); loud=0
        with sd.InputStream(samplerate=rate,channels=input_info['channels'],dtype='float32',blocksize=block,device=mic) as stream:
            while len(frames)<500 and (started or time.monotonic()-begin<wait):
                frame,overflow=stream.read(block); frame=frame.mean(axis=1).astype(np.float32,copy=False); rms=float(np.sqrt(np.mean(frame**2)))
                if overflow: logging.warning('Audio buffer overflow')
                if not started:
                    pre.append(frame)
                    loud=loud+1 if rms>=threshold else 0
                    if loud>=3:
                        started=True; frames=list(pre); reporter.mark('listening')
                else:
                    frames.append(frame); quiet=quiet+1 if rms<threshold else 0
                    if quiet>=silence_blocks: break
        if not started or len(frames)<12: return ''
        reporter.mark('transcribing'); begin=time.monotonic()
        segments,_=model.transcribe(resample(np.concatenate(frames),rate,16000,np),language='vi',beam_size=1,vad_filter=True,condition_on_previous_text=False)
        result=' '.join(s.text.strip() for s in segments).strip()
        logging.info('STT %.2fs',time.monotonic()-begin)
        return result
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
    logging.info('READY — microphone local, half-duplex. Ctrl+C stops.')
    active_until=0
    alerts=ReminderSpeaker()
    def say(text):
        reporter.mark('speaking'); speak(text)
    while True:
        try:
            alerts.poll(speak,reporter)
            # Keyboard input and voice input share a single playback process.
            if play_queued(speak,reporter,lambda text:speak(text,strict=True)):continue
            tts.release_idle()
            active=time.monotonic()<active_until
            reporter.mark('followup' if active else 'standby')
            text=record(2 if not active else max(1,min(5,active_until-time.monotonic())))
            if not text: continue
            command=wake_command(text)
            if command is None:
                if not active: continue
                command=text
            if not command:
                logging.info('WAKE'); say('Tôi đang nghe.'); active_until=time.monotonic()+followup; continue
            if norm(command).strip(' .!?') in ('tam biet','dung nghe','thoi duoc roi','ngung nghe','khong can nua'):
                active_until=0; say('Vâng.'); continue
            logging.info('THINKING'); reporter.mark('thinking'); started=time.monotonic()
            play_stream(stream_chat(command),say,split_sentence,on_first=lambda:logging.info('FIRST SPEECH QUEUED %.2fs',time.monotonic()-started))
            logging.info('RESPONSE INCLUDING PLAYBACK %.2fs',time.monotonic()-started)
            active_until=time.monotonic()+followup; logging.info('FOLLOWUP')
        except (OSError,ValueError,RuntimeError,sd.PortAudioError) as e:
            logging.warning('Voice I/O: %s',e); reporter.mark('error'); active_until=0; time.sleep(3)
if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: print('Voice stopped.')
