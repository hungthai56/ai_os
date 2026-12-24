"""Small, dependency-free resource monitor and bounded inference profiles."""
import ctypes
import os
import platform
import shutil
from pathlib import Path

PROFILES = {
    'lite': {'label':'Siêu nhẹ', 'model':'qwen2.5:0.5b', 'num_ctx':1536, 'num_predict':96, 'num_thread':2, 'keep_alive':'3m'},
    'balanced': {'label':'Cân bằng', 'model':'qwen2.5:1.5b', 'num_ctx':2048, 'num_predict':128, 'num_thread':2, 'keep_alive':'5m'},
    'agent': {'label':'Agent Qwen 3.5', 'model':'qwen3.5:2b', 'num_ctx':4096, 'num_predict':192, 'num_thread':2, 'keep_alive':'3m'},
    'agent_lite': {'label':'Agent nhẹ Qwen 3', 'model':'qwen3:1.7b', 'num_ctx':4096, 'num_predict':192, 'num_thread':2, 'keep_alive':'3m'},
    'quality': {'label':'Chất lượng', 'model':'qwen2.5:3b', 'num_ctx':2048, 'num_predict':160, 'num_thread':2, 'keep_alive':'2m'},
}

def hardware(directory):
    out={'cpu_threads':os.cpu_count(), 'platform':platform.system()}
    try:
        if os.name=='nt':
            class Memory(ctypes.Structure):
                _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
            m=Memory(); m.length=ctypes.sizeof(m)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                out.update(ram_total_mb=m.total//1048576,ram_available_mb=m.available//1048576)
        else:
            vals={k:int(v.split()[0]) for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
            out.update(ram_total_mb=vals['MemTotal']//1024,ram_available_mb=vals['MemAvailable']//1024)
    except (OSError,KeyError,ValueError,AttributeError): pass
    try: out['disk_free_mb']=shutil.disk_usage(directory).free//1048576
    except OSError: pass
    return out

def options(profile):
    p=PROFILES[profile]
    return {k:p[k] for k in ('num_ctx','num_predict','num_thread')} | {'temperature':0.4,'num_gpu':0}

def throughput(event):
    n=event.get('eval_count',0); d=event.get('eval_duration',0)
    return round(n*1e9/d,2) if isinstance(n,(int,float)) and isinstance(d,(int,float)) and d>0 else None
