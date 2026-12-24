@echo off
setlocal
cd /d "%~dp0"
echo Close Core, Voice and Supervisor before restore.
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" app\recovery.py restore
) else (
 py -3 app\recovery.py restore
)
pause
