@echo off
setlocal
cd /d "%~dp0"
set "HUNG_DATA=%USERPROFILE%\.hung-ai-preview"
set "HUNG_CONFIG=%CD%\config.json"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" app\voice_check.py
if errorlevel 1 (
 echo Run REPAIR-VOICE-WINDOWS.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" app\voice.py
pause
