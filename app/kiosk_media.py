"""Run only in the logged-in kiosk session, never as root/system service."""
import json
import os
import subprocess
import sys
import time
from urllib.request import Request,urlopen
from media import valid_url
def post(path,data):
    req=Request('http://127.0.0.1:8765/api/media/'+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=2) as r: return json.load(r)
def main():
    if os.geteuid()==0 or len(sys.argv)!=2: return
    profile=sys.argv[1]
    while True:
        try:
            item=post('take',{}).get('item')
            if item and valid_url(item.get('url')):
                ok=False
                try:
                    # Separate window in the existing Chromium session; no shell.
                    subprocess.Popen(['/usr/bin/chromium','--user-data-dir='+profile,'--new-window',item['url']],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    ok=True
                except OSError: pass
                post('ack',{'id':item['id'],'ok':ok})
        except (OSError,ValueError,KeyError,TypeError): pass
        time.sleep(2)
if __name__=='__main__': main()
