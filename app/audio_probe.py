"""Enumerate endpoints without recording or playing audio."""
import json
from audio_devices import inventory,default_index,select,AudioConfigurationError
def main():
    try:
        import sounddevice as sd
        devices=inventory(sd)
        result={'ok':True,'devices':devices,'default_input':default_index(sd,'input'),'default_output':default_index(sd,'output')}
        for direction,rate in [('input',16000),('output',22050)]:
            try:result['selected_'+direction]=select(sd,direction,preferred_rate=rate)['index']
            except AudioConfigurationError:result['selected_'+direction]=None
        print(json.dumps(result,ensure_ascii=True))
    except Exception:
        print(json.dumps({'ok':False,'error':'Không truy cập được danh sách âm thanh. Kiểm tra driver và quyền Windows.'},ensure_ascii=True))
if __name__=='__main__': main()
