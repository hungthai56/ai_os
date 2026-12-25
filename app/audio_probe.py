"""Enumerate endpoints without recording or playing audio."""
import json,os,platform,subprocess
from audio_devices import inventory,default_index,select,AudioConfigurationError
def alsa_probe():
    try:
        p=subprocess.run(['aplay','-l'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=5,env={**os.environ,'LC_ALL':'C'})
        rows=[{'name':line.strip(),'kind':'output','default':False} for line in p.stdout.splitlines() if line.startswith('card ')]
        return {'ok':True,'backend':'alsa','platform':'Linux','devices':rows[:100],
                'note':'Danh sách ALSA phần cứng. Chưa có danh sách index Voice; cài Voice hoặc kiểm tra Âm thanh Linux.'}
    except (OSError,subprocess.SubprocessError):
        return {'ok':False,'platform':'Linux','error':'Không đọc được ALSA. Kiểm tra card âm thanh, driver và quyền /dev/snd.'}
def detect():
    system=platform.system()
    try:
        import sounddevice as sd
        devices=inventory(sd)
        result={'ok':True,'backend':'portaudio','platform':system,'devices':devices,'default_input':default_index(sd,'input'),'default_output':default_index(sd,'output')}
        for direction,rate in [('input',16000),('output',22050)]:
            try:result['selected_'+direction]=select(sd,direction,preferred_rate=rate)['index']
            except AudioConfigurationError:result['selected_'+direction]=None
        return result
    except Exception:
        if system=='Linux':return alsa_probe()
        return {'ok':False,'platform':system,'error':'Không đọc được thiết bị âm thanh. Kiểm tra Windows Sound, driver và quyền microphone.' if system=='Windows' else 'Không đọc được thiết bị âm thanh. Kiểm tra driver và quyền hệ điều hành.'}
def main():print(json.dumps(detect(),ensure_ascii=True))
if __name__=='__main__':main()
