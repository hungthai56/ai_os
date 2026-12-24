import os,sys,webbrowser,threading
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'app'))
os.environ.setdefault('HUNG_CONFIG',str(root/'config.json'))
os.environ.setdefault('HUNG_DATA',str(Path.home()/'.hung-ai-preview'))
from core import Core,Handler,ThreadingHTTPServer,config
if __name__=='__main__':
    cfg=config(); cfg['desktop_actions']=os.name=='nt' and cfg.get('desktop_actions',False)
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler); server.core=Core(os.environ['HUNG_DATA'],cfg)
    print('HUNG AI: http://127.0.0.1:8765 | Ctrl+C to stop',flush=True)
    if '--no-browser' not in sys.argv: threading.Timer(.5,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
