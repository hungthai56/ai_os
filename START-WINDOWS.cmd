@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
start "Hung AI Core" cmd /c PREVIEW-WINDOWS.cmd
timeout /t 3 /nobreak >nul
start "Hung AI Voice" cmd /c VOICE-WINDOWS.cmd
