@echo off
setlocal
cd /d "%~dp0"
echo Windows fullscreen preview. Start Hung AI first if it is not running.
where msedge >nul 2>nul
if not errorlevel 1 (
 start "" msedge --app=http://127.0.0.1:8765/
 exit /b 0
)
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
 start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --app=http://127.0.0.1:8765/
 exit /b 0
)
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" (
 start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" --app=http://127.0.0.1:8765/
 exit /b 0
)
start "" http://127.0.0.1:8765/
