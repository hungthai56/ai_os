@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
echo Hung AI: keyboard input and Vietnamese speaker output. Microphone disabled.
".venv\Scripts\python.exe" supervisor.py --speaker-only
pause
