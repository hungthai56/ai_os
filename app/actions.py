"""Local desktop actions: exact allowlist; never run model-generated shell."""
import os
import subprocess
import webbrowser
from pathlib import Path

WINDOWS_APPS={
    'may tinh':('calc.exe','Máy tính'),
    'calculator':('calc.exe','Máy tính'),
    'notepad':('notepad.exe','Notepad'),
    'ghi chu notepad':('notepad.exe','Notepad'),
    'paint':('mspaint.exe','Paint'),
    'file explorer':('explorer.exe','File Explorer'),
    'thu muc':('explorer.exe','File Explorer'),
}
WEBSITES={'youtube':'https://www.youtube.com/','google':'https://www.google.com/'}

def desktop(command,enabled=False):
    if not command.startswith('mo '): return None
    target=command[3:].strip()
    if target not in WINDOWS_APPS and target not in WEBSITES: return None
    if not enabled or os.name!='nt':
        return 'unsupported','Điều khiển desktop chỉ bật trong Windows Preview khi bạn cho phép.'
    try:
        if target in WEBSITES:
            if not webbrowser.open(WEBSITES[target]): raise OSError('browser unavailable')
            return 'action','Đã gửi yêu cầu mở '+target+'. Trang web cần Internet.'
        exe,label=WINDOWS_APPS[target]
        root=Path(os.environ.get('SystemRoot',r'C:\Windows'))
        path=root/('explorer.exe' if exe=='explorer.exe' else 'System32')
        if exe!='explorer.exe': path=path/exe
        subprocess.Popen([str(path)],shell=False,cwd=str(root))
        return 'action','Đã gửi yêu cầu khởi chạy '+label+'.'
    except (OSError,ValueError):
        return 'unavailable','Không khởi chạy được ứng dụng. Tôi chưa xác nhận mở thành công.'
