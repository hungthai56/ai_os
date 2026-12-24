@echo off
setlocal
cd /d "%~dp0"
echo Close all Hung AI windows before rollback.
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" update.py rollback
) else (
 py -3 update.py rollback
)
pause
