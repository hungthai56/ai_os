"""Select usable PortAudio endpoints without opening a recording stream."""
import math,platform

class AudioConfigurationError(ValueError):
    pass

def inventory(sd):
    try:
        devices=list(sd.query_devices())
        hosts=list(sd.query_hostapis())
    except Exception as exc:
        raise AudioConfigurationError('Cannot enumerate audio devices: '+str(exc)) from exc
    rows=[]
    for i,d in enumerate(devices):
        host=d.get('hostapi',-1)
        rows.append({'index':i,'name':str(d.get('name','Unknown')),'inputs':int(d.get('max_input_channels',0)),'outputs':int(d.get('max_output_channels',0)),'rate':float(d.get('default_samplerate',0)),'host':str(hosts[host].get('name','')) if 0<=host<len(hosts) else ''})
    return rows

def default_index(sd,direction):
    try:
        n=int(sd.default.device[0 if direction=='input' else 1])
        return n if n>=0 else None
    except Exception: return None

def select(sd,direction,configured=None,preferred_rate=16000):
    rows=inventory(sd)
    count='inputs' if direction=='input' else 'outputs'
    checker=sd.check_input_settings if direction=='input' else sd.check_output_settings
    dtype='float32' if direction=='input' else 'int16'
    default=default_index(sd,direction)
    if configured is not None:
        candidates=[d for d in rows if d['index']==configured and d[count]>0]
        if not candidates:raise AudioConfigurationError(f'Configured {direction} index {configured} is unavailable. Choose a valid index or clear it in Settings.')
    else:
        # Never auto-select loopback or line-in as a microphone.
        if direction=='input':
            rows=[d for d in rows if not any(word in d['name'].lower() for word in ('stereo mix','loopback','what u hear','line in','line-in','monitor of'))]
        def priority(d):
            host=d['host'].lower()
            return (d['index']!=default,0 if 'wasapi' in host else 1 if 'mme' in host else 2 if 'directsound' in host else 3,d['index'])
        candidates=sorted((d for d in rows if d[count]>0),key=priority)
    for d in candidates:
        rates=[preferred_rate]
        if math.isfinite(d['rate']) and 8000<=d['rate']<=192000 and round(d['rate']) not in rates:rates.append(round(d['rate']))
        for rate in rates:
            for channels in range(1,min(2,d[count])+1):
                try:checker(device=d['index'],channels=channels,dtype=dtype,samplerate=rate)
                except Exception:continue
                return {**d,'selected_rate':rate,'channels':channels}
    hint='Check Windows Sound, microphone privacy and driver. Run AUDIO-DEVICES.cmd.' if platform.system()=='Windows' else 'Check Linux ALSA/PipeWire, audio device permissions and driver.' if platform.system()=='Linux' else 'Check audio device settings and driver.'
    raise AudioConfigurationError('No compatible '+direction+' device. '+hint)

def resample(samples,source_rate,target_rate,np):
    """Convert mono PCM using interpolation; simple low-pass box averaging for integer downsampling."""
    if source_rate==target_rate or len(samples)==0:return samples
    if source_rate%target_rate==0:
        ratio=source_rate//target_rate
        if ratio>1 and len(samples)>=ratio:
            n=len(samples)//ratio
            return samples[:n*ratio].reshape(n,ratio).mean(axis=1).astype(samples.dtype)
    size=max(1,round(len(samples)*target_rate/source_rate))
    positions=np.arange(size,dtype=np.float64)*source_rate/target_rate
    return np.interp(positions,np.arange(len(samples)),samples).astype(samples.dtype)
