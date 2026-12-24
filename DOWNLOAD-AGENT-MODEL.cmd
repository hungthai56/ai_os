@echo off
setlocal
set "OLLAMA_HOST=127.0.0.1:11434"
ollama pull qwen3.5:2b
if errorlevel 1 (
 echo Download failed. Update Ollama from https://ollama.com/download and retry.
 pause
 exit /b 1
)
echo Ready. Start Hung AI, open Performance and select Agent Qwen 3.5.
pause
