#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
id hungai >/dev/null 2>&1 || exit 1
apt-get update
apt-get install -y --no-install-recommends python3-venv
python3 -m venv /opt/hung-ai/vision-venv
/opt/hung-ai/vision-venv/bin/pip install -r /opt/hung-ai/requirements-vision.txt
/opt/hung-ai/vision-venv/bin/python -c 'import cv2; print(cv2.__version__)'
usermod -aG video hungai
systemctl restart hung-ai
echo 'Use local dashboard to grant camera permission; no continuous capture.'
