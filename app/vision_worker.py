"""Short-lived OpenCV capture worker. stdout JSON only; release camera before exit."""
import argparse
import base64
import json
import os
import time

def analyze(frame,cv):
    cv.setNumThreads(1)
    h,w=frame.shape[:2]
    if w>480:
        frame=cv.resize(frame,(480,max(1,round(h*480/w))),interpolation=cv.INTER_AREA)
    gray=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
    avg=float(gray.mean())
    detector=cv.CascadeClassifier(cv.data.haarcascades+'haarcascade_frontalface_default.xml')
    if detector.empty(): raise RuntimeError('Face model unavailable')
    faces=detector.detectMultiScale(cv.equalizeHist(gray),scaleFactor=1.15,minNeighbors=6,minSize=(35,35))
    result={'ok':True,'faces':len(faces),'brightness':round(avg,1),'light':'dark' if avg<65 else 'bright' if avg>190 else 'normal','width':int(frame.shape[1]),'height':int(frame.shape[0])}
    return result,frame

def capture(index,preview=False):
    try: import cv2 as cv
    except ImportError: return {'ok':False,'error':'Chưa cài OpenCV. Chạy SETUP-VISION-WINDOWS.cmd hoặc setup-vision.sh.'}
    cam=None
    try:
        cam=cv.VideoCapture(index,cv.CAP_DSHOW) if os.name=='nt' else cv.VideoCapture(index)
        if not cam.isOpened() and os.name=='nt':
            cam.release(); cam=cv.VideoCapture(index)
        if not cam.isOpened(): return {'ok':False,'error':'Không mở được webcam. Kiểm tra quyền camera hoặc ứng dụng khác đang sử dụng.'}
        cam.set(cv.CAP_PROP_FRAME_WIDTH,640); cam.set(cv.CAP_PROP_FRAME_HEIGHT,480)
        frame=None
        # Let auto-exposure settle; keep only the last successful frame.
        for _ in range(8):
            ok,img=cam.read()
            if ok and img is not None and img.size: frame=img
            time.sleep(.05)
        if frame is None: return {'ok':False,'error':'Webcam không trả về hình ảnh.'}
        result,small=analyze(frame,cv)
        if preview:
            ok,buf=cv.imencode('.jpg',small,[cv.IMWRITE_JPEG_QUALITY,75])
            if ok: result['jpeg']=base64.b64encode(buf.tobytes()).decode('ascii')
        return result
    except (RuntimeError,ValueError,cv.error):
        return {'ok':False,'error':'Không phân tích được ảnh webcam.'}
    finally:
        if cam is not None: cam.release()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--camera',type=int,default=0); p.add_argument('--preview',action='store_true'); a=p.parse_args()
    print(json.dumps(capture(a.camera,a.preview),ensure_ascii=True))
if __name__=='__main__': main()
