@echo off
setlocal
set "OLLAMA_HOST=127.0.0.1:11434"
ollama pull qwen2.5:0.5b
if errorlevel 1 (echo Download failed. Start Ollama and retry.) else (echo Ready. Select Lite in Hung AI.)
pause
