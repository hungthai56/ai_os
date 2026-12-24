@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" app\recovery.py config-backup
) else (
 py -3 app\recovery.py config-backup
)
pause
