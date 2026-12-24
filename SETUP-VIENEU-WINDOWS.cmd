@echo off
setlocal
cd /d "%~dp0"
echo Optional experimental VieNeu Nano. Downloads models once. Existing voice environment untouched.
if not exist ".venv-vieneu\Scripts\python.exe" (
 py -3.12 -m venv .venv-vieneu
 if errorlevel 1 goto fail
)
".venv-vieneu\Scripts\python.exe" -m pip install "vieneu==3.5.4"
if errorlevel 1 goto fail
set "HF_HUB_OFFLINE=0"
set "OMP_NUM_THREADS=2"
set "PYTHONIOENCODING=utf-8"
".venv-vieneu\Scripts\python.exe" app\vieneu_worker.py --warmup
if errorlevel 1 goto fail
echo Select VieNeu Nano in Settings, save and restart.
pause
exit /b 0
:fail
echo VieNeu setup failed. Piper still works. Send error above.
pause
exit /b 1
