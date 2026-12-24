"""Enumerate audio devices without recording or playing audio."""
import json
def main():
    try:
        import sounddevice as sd
        devices=[{'index':i,'name':str(d['name']),'inputs':int(d['max_input_channels']),'outputs':int(d['max_output_channels'])} for i,d in enumerate(sd.query_devices())]
        print(json.dumps({'ok':True,'devices':devices},ensure_ascii=True))
    except Exception:
        print(json.dumps({'ok':False,'error':'Không truy cập được danh sách âm thanh. Cài Voice và kiểm tra driver.'},ensure_ascii=True))
if __name__=='__main__': main()
