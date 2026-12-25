#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ $(id -u) == 950 ]] || exit 1
D=/var/lib/hung-ai
R=$D/runtime
mkdir -p "$R" "$D/models" "$D/ollama-models" "$D/cache"
export XDG_CACHE_HOME="$D/cache" HF_HOME="$D/cache/huggingface" TMPDIR="$D/cache"
export UV_PYTHON_INSTALL_DIR="$R/python" UV_CACHE_DIR="$D/cache/uv" UV_LINK_MODE=copy
export HF_HUB_OFFLINE=0 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
if [[ ! -x "$R/ollama/bin/ollama" ]]; then
  stage=$(mktemp -d "$R/ollama-stage.XXXXXX")
  curl --fail --location --retry 3 https://ollama.com/download/ollama-linux-amd64.tar.zst -o "$stage/ollama.tar.zst"
  mkdir "$stage/payload"
  tar --zstd --no-same-owner --no-same-permissions -xf "$stage/ollama.tar.zst" -C "$stage/payload"
  [[ -x "$stage/payload/bin/ollama" ]]
  rm "$stage/ollama.tar.zst"
  [[ ! -e "$R/ollama" ]] || { echo 'Incomplete Ollama folder; inspect manually.'; exit 1; }
  mv "$stage/payload" "$R/ollama"
  rmdir "$stage"
fi
[[ "$1" == 2 ]] || exit 0
# Python 3.12 for the same voice dependency family as Windows. No system pip changes.
python3 -m venv "$R/bootstrap"
"$R/bootstrap/bin/python" -m pip install --no-cache-dir uv
UV="$R/bootstrap/bin/uv"
"$UV" python install 3.12
[[ -x "$R/voice/bin/python" ]] || "$UV" venv --python 3.12 "$R/voice"
"$UV" pip install --python "$R/voice/bin/python" 'numpy>=1.26,<3' 'sounddevice>=0.5,<1' 'piper-tts>=1.3,<2' 'edge-tts==7.4.2' 'av>=12,<20'
[[ -x "$R/vieneu/bin/python" ]] || "$UV" venv --python 3.12 "$R/vieneu"
"$UV" pip install --python "$R/vieneu/bin/python" 'vieneu==3.5.4'
"$R/voice/bin/python" - <<'PY'
from pathlib import Path
from urllib.request import urlretrieve
p=Path('/var/lib/hung-ai/models')
base='https://huggingface.co/rhasspy/piper-voices/resolve/main/vi/vi_VN/vais1000/medium/'
for name in ('vi_VN-vais1000-medium.onnx','vi_VN-vais1000-medium.onnx.json'):
    target=p/name
    if not target.is_file() or not target.stat().st_size:
        tmp=p/(name+'.part');urlretrieve(base+name,tmp);tmp.replace(target)
PY
"$R/vieneu/bin/python" /opt/hung-ai/app/vieneu_worker.py --warmup
"$R/voice/bin/python" /opt/hung-ai/app/voice_check.py --speaker-only
touch "$R/voice-ready"
