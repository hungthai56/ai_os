@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
echo Close all existing Hung AI Core and Voice windows first.
echo 1. Keyboard + Vietnamese spoken replies (no microphone)
echo 2. Microphone + spoken replies
echo 3. Keyboard only (silent)
choice /C 123 /N /M "Choose audio mode [1/2/3]: "
if errorlevel 3 (
 ".venv\Scripts\python.exe" supervisor.py
) else if errorlevel 2 (
 ".venv\Scripts\python.exe" supervisor.py --voice
) else (
 ".venv\Scripts\python.exe" supervisor.py --speaker-only
)
pause
