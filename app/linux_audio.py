"""Ultra Live: route synthesized mono PCM through the desktop's PipeWire sink.

Only the two local trusted service/session UIDs can use the AF_UNIX socket.
The service can query endpoints or play bounded PCM; it cannot record or run commands.
"""
import json,os,socket,struct,subprocess
from pathlib import Path

SOCKET='/run/hung-audio/bridge.sock'
MAX_PCM=8*1024*1024
MAX_REPLY=128*1024
def peer(sock):
    return struct.unpack('3i',sock.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,struct.calcsize('3i')))[1]
def command(args,timeout=4):
    p=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout,check=True)
    return p.stdout
def probe():
    default=command(['pactl','get-default-sink']).strip()
    sinks=json.loads(command(['pactl','-f','json','list','sinks']))
    sources=json.loads(command(['pactl','-f','json','list','sources']))
    rows=[]
    for item in sinks:
        name=str(item.get('name',''))
        rows.append({'name':str(item.get('description') or name)[:200],'kind':'output','default':name==default,'dummy':name=='auto_null'})
    for item in sources:
        if str(item.get('name','')).endswith('.monitor'):continue
        rows.append({'name':str(item.get('description') or item.get('name',''))[:200],'kind':'input','default':False})
    return {'ok':True,'backend':'pipewire','platform':'Linux','devices':rows[:100],
            'note':'Hung AI phát qua thiết bị đầu ra mặc định của Linux. Chọn loa/tai nghe trong Âm thanh (pavucontrol). Không cần index.'}
def validate_play(meta):
    if type(meta.get('rate')) is not int or not 8000<=meta['rate']<=96000:raise ValueError('rate')
    if type(meta.get('size')) is not int or not 0<meta['size']<=MAX_PCM or meta['size']%2:raise ValueError('size')
    if meta['size']/(meta['rate']*2)>90:raise ValueError('duration')
def playback(data,rate):
    subprocess.run(['paplay','--raw','--format=s16le','--channels=1','--rate='+str(rate)],
                   input=data,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                   timeout=min(100,len(data)/(rate*2)+15),check=True)
def request(meta,data=b'',path=SOCKET):
    import pwd
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(105 if meta.get('op')=='play' else 8)
        s.connect(path)
        if peer(s)!=pwd.getpwnam('hung').pw_uid:raise PermissionError('Unexpected audio server UID')
        s.sendall(json.dumps(meta,separators=(',',':')).encode()+b'\n'+data)
        with s.makefile('rb') as r:
            line=r.readline(MAX_REPLY+1)
        if not line or len(line)>MAX_REPLY:raise ValueError('Invalid audio reply')
        result=json.loads(line)
        if not result.get('ok'):raise OSError(result.get('error','Audio unavailable'))
        return result
def play(data,rate):
    meta={'op':'play','size':len(data),'rate':int(rate)}
    validate_play(meta)
    request(meta,data)
def serve():
    import pwd,socketserver,threading
    if os.getuid()!=pwd.getpwnam('hung').pw_uid or os.getuid()==0:raise PermissionError('Desktop session only')
    service_uid=pwd.getpwnam('hungai').pw_uid
    playback_lock=threading.Lock()
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            if peer(self.request)!=service_uid:return
            self.request.settimeout(10)
            try:
                line=self.rfile.readline(257)
                if not line or len(line)>256:raise ValueError('request')
                meta=json.loads(line)
                if meta.get('op')=='probe':result=probe()
                elif meta.get('op')=='play':
                    validate_play(meta)
                    data=self.rfile.read(meta['size'])
                    if len(data)!=meta['size']:raise ValueError('truncated')
                    with playback_lock:playback(data,meta['rate'])
                    result={'ok':True}
                else:raise ValueError('operation')
            except (OSError,ValueError,TypeError,AttributeError,subprocess.SubprocessError):
                result={'ok':False,'error':'Âm thanh Linux chưa sẵn sàng. Kiểm tra Âm thanh và thiết bị đầu ra mặc định.'}
            try:self.wfile.write(json.dumps(result,ensure_ascii=True).encode()+b'\n')
            except OSError:pass
    class Server(socketserver.ThreadingUnixStreamServer):
        daemon_threads=True
    path=Path(SOCKET)
    # The protected directory is created by systemd; replace only our stale socket.
    if path.exists():
        if not path.is_socket() or path.stat().st_uid!=os.getuid():raise PermissionError('Unexpected audio socket')
        path.unlink()
    with Server(SOCKET,Handler) as server:
        os.chmod(SOCKET,0o660)
        server.serve_forever()
if __name__=='__main__':serve()
