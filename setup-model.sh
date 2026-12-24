#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
[[ -f /etc/hung-ai/config.json ]] || exit 1
MODEL=${1:-qwen2.5:1.5b}
[[ $MODEL =~ ^(qwen2\.5:(0\.5b|1\.5b|3b)|qwen3\.5:2b|qwen3:1\.7b)$ ]] || exit 1
if ! command -v ollama >/dev/null; then
  tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
  curl -fL --retry 3 https://ollama.com/install.sh -o "$tmp"
  read -r -p 'Install official Ollama script? [y/N] ' ok
  [[ $ok == y || $ok == Y ]] || exit 1
  sh "$tmp"
fi
install -d /etc/systemd/system/ollama.service.d
printf '[Service]\nEnvironment="OLLAMA_HOST=127.0.0.1:11434"\nEnvironment="OLLAMA_NUM_PARALLEL=1"\nEnvironment="OLLAMA_MAX_LOADED_MODELS=1"\n' >/etc/systemd/system/ollama.service.d/hung-ai.conf
systemctl daemon-reload
systemctl enable --now ollama
systemctl restart ollama
for i in {1..30}; do curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break; sleep 1; done
OLLAMA_HOST=127.0.0.1:11434 ollama pull "$MODEL"
python3 - "$MODEL" <<'PY'
import json,sys,pathlib
p=pathlib.Path('/etc/hung-ai/config.json'); d=json.loads(p.read_text()); d['model']=sys.argv[1]; p.write_text(json.dumps(d,indent=2)+'\n')
PY
systemctl restart hung-ai
echo 'Model downloaded. If a profile was previously saved, choose the new profile from the local web interface.'
