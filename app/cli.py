import sys
from core import local_json
def main():
    while True:
        try: text=' '.join(sys.argv[1:]) if len(sys.argv)>1 else input('Bạn: ')
        except (EOFError,KeyboardInterrupt): break
        if text.strip():
            try: print(local_json('http://127.0.0.1:8765/api/chat',{'text':text},timeout=130)['answer'])
            except OSError as e: print('Core chưa sẵn sàng:',e)
        if len(sys.argv)>1: break
if __name__=='__main__': main()
