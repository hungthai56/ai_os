"""Opt-in, on-demand local vision. No images on disk, no cloud, no identification."""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

ROOT=Path(__file__).resolve().parent

class Vision:
    def __init__(self,cfg):
        self.cfg=cfg
        self.enabled=cfg.get('vision_enabled',False) is True
        self.lock=threading.Lock()
        self.worker=ROOT/'vision_worker.py'
    def python(self):
        linux=Path('/opt/hung-ai/vision-venv/bin/python')
        return str(linux) if os.name!='nt' and linux.is_file() else sys.executable
    def status(self):
        return {'enabled':self.enabled,'busy':self.lock.locked(),'camera_index':self.cfg.get('camera_index',0)}
    def set_enabled(self,enabled):
        if type(enabled) is not bool: return {'ok':False,'error':'Giá trị không hợp lệ.'}
        if not self.lock.acquire(blocking=False): return {'ok':False,'error':'Camera đang xử lý, thử lại sau.'}
        try:
            self.enabled=enabled
            return {'ok':True,**self.status(),'busy':False}
        finally: self.lock.release()
    def capture(self,preview=False):
        if not self.lock.acquire(blocking=False):
            return {'ok':False,'error':'Camera đang bận.'}
        try:
            if not self.enabled: return {'ok':False,'error':'Camera đang tắt. Hãy bật quyền camera trên giao diện.'}
            index=self.cfg.get('camera_index',0)
            if type(index) is not int or not 0<=index<=9:
                return {'ok':False,'error':'camera_index phải là số từ 0 đến 9.'}
            args=[self.python(),str(self.worker),'--camera',str(index)]
            if preview: args.append('--preview')
            try:
                proc=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,check=False,encoding='utf-8',errors='replace',env={**os.environ,'PYTHONIOENCODING':'utf-8'})
                if proc.returncode!=0: raise ValueError('worker failed')
                result=json.loads(proc.stdout)
                if not isinstance(result,dict) or type(result.get('ok')) is not bool: raise ValueError('invalid worker result')
                if not preview: result.pop('jpeg',None)
                return result
            except subprocess.TimeoutExpired: return {'ok':False,'error':'Camera phản hồi quá lâu. Đã dừng tiến trình chụp.'}
            except (OSError,ValueError): return {'ok':False,'error':'Không chạy được Vision Worker. Hãy cài Vision và kiểm tra webcam.'}
        finally: self.lock.release()

def describe(result):
    if not result.get('ok'): return 'unavailable',result.get('error','Không đọc được camera.')
    n=result['faces']; light=result['light']
    lighting={'dark':'khá tối','normal':'sáng vừa','bright':'khá sáng'}.get(light,'chưa rõ')
    face=f'Phát hiện {n} vùng giống khuôn mặt nhìn thẳng' if n else 'Chưa phát hiện khuôn mặt nhìn thẳng'
    return 'action',f'{face} trong khung hình; ảnh {lighting}. Đây chỉ là nhận diện cơ bản, không xác định danh tính hay khẳng định số người trong phòng.'
