@echo off
setlocal
cd /d "%~dp0"
echo Close all Hung AI windows before updating.
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" update.py update
) else (
 py -3 update.py update
)
pause
