#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
id hungai >/dev/null 2>&1 || exit 1
apt-get install -y --no-install-recommends python3-venv libportaudio2 alsa-utils libasound2-plugins
usermod -aG audio hungai
python3 -m venv /opt/hung-ai/venv
/opt/hung-ai/venv/bin/pip install -r /opt/hung-ai/requirements-voice.txt
runuser -u hungai -- env HOME=/var/lib/hung-ai HUNG_DATA=/var/lib/hung-ai /opt/hung-ai/venv/bin/python /opt/hung-ai/app/download_voice.py
echo 'Enable microphone explicitly: sudo systemctl enable --now hung-ai-voice'
