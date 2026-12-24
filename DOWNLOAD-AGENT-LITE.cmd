@echo off
setlocal
set "OLLAMA_HOST=127.0.0.1:11434"
ollama pull qwen3:1.7b
if errorlevel 1 (
 echo Download failed. Update Ollama from https://ollama.com/download and retry.
 pause
 exit /b 1
)
echo Ready. Start Hung AI, open Performance and select Agent nhe Qwen 3.
pause
