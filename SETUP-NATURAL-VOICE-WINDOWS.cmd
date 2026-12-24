@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run REPAIR-VOICE-WINDOWS.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-natural-voice.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -c "import edge_tts, av; from piper import SynthesisConfig; print('Natural Voice dependencies ready.')"
if errorlevel 1 goto fail
echo Open Hung AI Settings, choose Hoai My or Nam Minh, allow online TTS, save and restart.
pause
exit /b 0
:fail
echo Setup failed. Send the first error above. Offline Piper remains available.
pause
exit /b 1
