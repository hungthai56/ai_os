@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run SETUP-WINDOWS.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-vision.txt
if errorlevel 1 (
 echo Vision setup failed.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -c "import cv2; print('OpenCV',cv2.__version__)"
if errorlevel 1 (
 echo OpenCV import failed. Check Python 3.12 x64 and Visual C++ runtime.
 pause
 exit /b 1
)
echo Vision ready. Restart Hung AI and grant camera permission in the dashboard.
pause
