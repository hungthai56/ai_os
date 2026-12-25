"""One isolated local Nano process, bounded IPC, lazy load and idle release."""
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time

MAX_LINE=16*1024*1024
class NanoProcess:
    def __init__(self,python,worker,timeout=120,idle_seconds=45):
        self.python=str(python);self.worker=str(worker);self.timeout=timeout
        self.idle_seconds=idle_seconds;self.last_used=0;self.proc=None;self.results=None
    @staticmethod
    def read_results(proc,results):
        try:
            while True:
                line=proc.stdout.readline(MAX_LINE+1)
                if not line or len(line)>MAX_LINE or not line.endswith('\n'):break
                results.put(line,timeout=1)
        except (OSError,ValueError,queue.Full):pass
        finally:
            try:results.put_nowait(None)
            except queue.Full:pass
    def start(self):
        if self.proc is not None and self.proc.poll() is None:return
        self.close()
        env={**os.environ,'HF_HUB_OFFLINE':'1','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','PYTHONIOENCODING':'utf-8','PYTHONUNBUFFERED':'1'}
        self.proc=subprocess.Popen([self.python,self.worker,'--serve'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            text=True,encoding='utf-8',bufsize=1,env=env)
        self.results=queue.Queue(maxsize=2)
        threading.Thread(target=self.read_results,args=(self.proc,self.results),daemon=True,name='nano-ipc').start()
    def synthesize(self,text,voice,speed):
        self.start()
        try:
            self.proc.stdin.write(json.dumps({'text':text,'voice':voice,'speed':speed},ensure_ascii=False)+'\n')
            self.proc.stdin.flush()
            try:line=self.results.get(timeout=self.timeout)
            except queue.Empty:raise TimeoutError('Nano worker timed out') from None
            if line is None:raise ValueError('Nano worker closed')
            result=json.loads(line)
            if not isinstance(result,dict) or not isinstance(result.get('wav'),str):raise ValueError('Nano synthesis failed')
            self.last_used=time.monotonic()
            return result['wav']
        except (OSError,ValueError,TimeoutError):
            self.close();raise
    def release_idle(self):
        if self.proc is not None and time.monotonic()-self.last_used>=self.idle_seconds:self.close()
    def close(self):
        proc=self.proc;self.proc=None;self.results=None
        if proc is None:return
        try:
            if proc.stdin:proc.stdin.close()
            try:proc.wait(timeout=.5)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:proc.wait(timeout=2)
                except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=2)
        except (OSError,ValueError,subprocess.TimeoutExpired):pass
        finally:
            if proc.stdout:proc.stdout.close()
