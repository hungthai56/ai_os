@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
echo Close all existing Hung AI Core and Voice windows first.
choice /C YN /N /M "Enable microphone in managed mode? [Y/N] "
if errorlevel 2 (
 ".venv\Scripts\python.exe" supervisor.py
) else (
 ".venv\Scripts\python.exe" supervisor.py --voice
)
pause
