@echo off
setlocal
cd /d "%~dp0"
set "HUNG_DATA=%USERPROFILE%\.hung-ai-preview"
set "HUNG_CONFIG=%CD%\config.json"
if not exist ".venv\Scripts\python.exe" (
 py -3.12 -m venv .venv
 if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements-voice.txt
if errorlevel 1 goto fail
where ollama >nul 2>nul
if errorlevel 1 (
 echo Install Ollama from https://ollama.com/download and reopen this window.
 goto fail
)
set "OLLAMA_HOST=127.0.0.1:11434"
ollama pull qwen2.5:1.5b
if errorlevel 1 goto fail
".venv\Scripts\python.exe" app\download_voice.py
if errorlevel 1 goto fail
".venv\Scripts\python.exe" app\voice_check.py
if errorlevel 1 goto fail
echo Setup complete. Run PREVIEW-WINDOWS.cmd then VOICE-WINDOWS.cmd.
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.12 x64 and start Ollama, then retry.
pause
exit /b 1
