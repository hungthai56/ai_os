@echo off
setlocal
cd /d "%~dp0"
set "HUNG_DATA=%USERPROFILE%\.hung-ai-preview"
set "HUNG_CONFIG=%CD%\config.json"
echo Repair Hung AI Voice only. Existing AI models and memory are preserved.
echo Close Core and Voice before running this repair.
if not exist ".venv\Scripts\python.exe" (
 py -3.12 -m venv .venv
 if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip --version
if errorlevel 1 (
 ".venv\Scripts\python.exe" -m ensurepip --upgrade
 if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements-voice.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" app\voice_check.py --imports-only
if errorlevel 1 goto fail
".venv\Scripts\python.exe" app\voice_check.py --models-only
if errorlevel 1 (
 echo Downloading missing voice models. Internet required.
 ".venv\Scripts\python.exe" app\download_voice.py
 if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" app\voice_check.py
if errorlevel 1 goto fail
echo Voice repair complete. Run START-MANAGED-WINDOWS.cmd and choose Y.
pause
exit /b 0
:fail
echo Voice repair failed. Send the first error above. Python 3.12 x64 recommended.
pause
exit /b 1
