@echo off
setlocal
cd /d "%~dp0"
set "HUNG_DATA=%USERPROFILE%\.hung-ai-preview"
set "HUNG_CONFIG=%CD%\config.json"
".venv\Scripts\python.exe" app\voice.py --test-speaker
pause
