#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[[ $EUID == 0 ]] || { echo 'Run sudo bash install.sh'; exit 1; }
[[ $(uname -m) == x86_64 ]] || exit 1
. /etc/os-release
[[ ${ID:-} == debian && ${VERSION_ID:-} =~ ^(12|13)$ ]] || { echo 'Debian 12/13 required'; exit 1; }
[[ -d /run/systemd/system ]] || exit 1
apt-get update
apt-get install -y --no-install-recommends python3 ca-certificates curl
getent group hungai >/dev/null || groupadd --system hungai
id hungai >/dev/null 2>&1 || useradd --system --gid hungai --home-dir /var/lib/hung-ai --shell /usr/sbin/nologin hungai
install -d -m 0755 /opt/hung-ai/app /etc/hung-ai /opt/hung-ai/systemd
install -d -o hungai -g hungai -m 0700 /var/lib/hung-ai
install -m 0644 app/*.py app/index.html /opt/hung-ai/app/
install -m 0644 systemd/*.service /etc/systemd/system/
[[ -e /etc/hung-ai/config.json ]] || install -m 0644 config.json /etc/hung-ai/config.json
install -m 0644 requirements-voice.txt requirements-vision.txt /opt/hung-ai/
install -m 0755 setup-model.sh setup-voice.sh setup-vision.sh /opt/hung-ai/
printf '#!/bin/sh\nexec /usr/bin/python3 /opt/hung-ai/app/cli.py "$@"\n' >/usr/local/bin/hung-ai
chmod 755 /usr/local/bin/hung-ai
install -m 0755 kiosk/hung-ai-audio-devices.sh /usr/local/bin/hung-ai-audio-devices
systemctl daemon-reload
systemctl enable --now hung-ai
systemctl restart hung-ai
echo 'Run hung-ai "Mấy giờ rồi?"'
