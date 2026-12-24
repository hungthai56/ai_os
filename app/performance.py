"""Low overhead CPU sampling and RAM admission policy."""
import ctypes
import os
import threading
import time
from pathlib import Path
from resources import hardware, options

COLD_MIN_MB={'lite':1100,'balanced':1800,'quality':3000,'agent':4200,'agent_lite':2300}
def cpu_times():
    try:
        if os.name=='nt':
            class FileTime(ctypes.Structure):
                _fields_=[('low',ctypes.c_uint32),('high',ctypes.c_uint32)]
            idle,kernel,user=FileTime(),FileTime(),FileTime()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user)): return None
            def value(t): return (t.high<<32)|t.low
            return value(idle),value(kernel)+value(user)
        line=Path('/proc/stat').read_text().splitlines()[0].split()
        if line[0]!='cpu': return None
        v=[int(x) for x in line[1:9]]
        return v[3]+v[4],sum(v)
    except (OSError,ValueError,IndexError,AttributeError): return None

def cpu_percent(before,after):
    if before is None or after is None: return None
    idle=after[0]-before[0]; total=after[1]-before[1]
    if total<=0 or not 0<=idle<=total: return None
    return round(100*(total-idle)/total,1)

def plan(profile,available,loaded=None,adaptive=True):
    opts=options(profile)
    if available is None:
        return {'allowed':True,'options':opts,'mode':'unknown','message':'Chưa đọc được RAM; dùng cấu hình mặc định.'}
    if available<768 or (loaded is False and available<COLD_MIN_MB[profile]):
        return {'allowed':False,'options':opts,'mode':'blocked','message':'RAM khả dụng thấp. Hãy đóng ứng dụng khác hoặc chọn mô hình nhẹ hơn.'}
    if adaptive and available<1800:
        opts['num_ctx']=min(opts['num_ctx'],3072 if profile.startswith('agent') else 1536); opts['num_predict']=min(opts['num_predict'],128 if profile.startswith('agent') else 80)
        return {'allowed':True,'options':opts,'mode':'conserve','message':'Giảm ngữ cảnh và độ dài trả lời để tiết kiệm RAM.'}
    return {'allowed':True,'options':opts,'mode':'normal','message':'Tài nguyên trong giới hạn thiết lập.'}

class Performance:
    def __init__(self,directory,cfg):
        self.directory=directory
        self.adaptive=cfg.get('adaptive_performance',True) is True
        self.lock=threading.Lock()
        self.previous=cpu_times(); self.previous_at=time.monotonic()
        self.cpu=None; self.last_plan=None; self.activity='idle'; self.started=time.monotonic()
    def decide(self,profile,loaded=None):
        result=plan(profile,hardware(self.directory).get('ram_available_mb'),loaded,self.adaptive)
        with self.lock: self.last_plan=result
        return result
    def status(self):
        with self.lock:
            now=time.monotonic()
            if now-self.previous_at>=1:
                current=cpu_times(); self.cpu=cpu_percent(self.previous,current)
                self.previous=current; self.previous_at=now
            return {'cpu_percent':self.cpu,'activity':self.activity,'uptime_s':int(now-self.started),'adaptive':self.adaptive,'last_plan':self.last_plan}
    def mark(self,activity):
        with self.lock: self.activity=activity
