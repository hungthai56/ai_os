#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 && -d /run/live ]] || exit 1
mountpoint -q /var/lib/hung-ai || { echo 'Attach HDD data first using Chọn HDD dữ liệu.'; exit 1; }
echo 'Downloads Ollama CPU, Qwen3 1.7B and optional Vietnamese offline speech onto HDD.'
echo 'Internet required for first installation. No paid API or physical disk format.'
read -r -p 'Install [1 AI only / 2 AI + offline voice / Enter cancel]: ' mode
[[ $mode == 1 || $mode == 2 ]] || exit 0
# All downloaded executables and Python packages are installed and run as hungai, not root.
# Complete the AI setup independently so a failed voice installation cannot disable chat.
runuser -u hungai -- env HOME=/var/lib/hung-ai HUNG_DATA=/var/lib/hung-ai /bin/bash /opt/hung-ai/ultra/setup-user.sh 1
systemctl start hung-ultra-ollama.service
for i in {1..45}; do
  curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
  sleep 1
done
runuser -u hungai -- env HOME=/var/lib/hung-ai OLLAMA_HOST=127.0.0.1:11434 /var/lib/hung-ai/runtime/ollama/bin/ollama pull qwen3:1.7b
if [[ $mode == 2 ]]; then
  systemctl stop hung-ultra-speaker.service
  if ! runuser -u hungai -- env HOME=/var/lib/hung-ai HUNG_DATA=/var/lib/hung-ai /bin/bash /opt/hung-ai/ultra/setup-user.sh 2; then
    echo 'Voice setup incomplete. AI model is ready; retry voice setup later.'
    exit 1
  fi
fi
if [[ -f /var/lib/hung-ai/runtime/voice-ready ]]; then systemctl start hung-ultra-speaker.service; fi
echo 'Setup complete. Open Hung AI, choose Agent nhẹ Qwen 3 and Trúc Ly offline.'
