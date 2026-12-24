@echo off
setlocal
set "OLLAMA_HOST=127.0.0.1:11434"
ollama pull qwen2.5:3b
if errorlevel 1 (echo Download failed. Start Ollama and retry.) else (echo Ready. Select Quality in Hung AI.)
pause
