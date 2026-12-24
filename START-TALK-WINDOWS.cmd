@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
echo Voice conversation requires a connected microphone.
echo Say Hung AI oi followed by your request. No keyboard required.
".venv\Scripts\python.exe" supervisor.py --voice
pause
