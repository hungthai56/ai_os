#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 && $(uname -m) == x86_64 ]] || exit 1
. /etc/os-release
[[ ${ID:-} == debian && ${VERSION_ID:-} == 13 ]] || exit 1
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d "${TMPDIR:-/var/tmp}/hung-ai-build.XXXXXX")
apt-get update
apt-get install -y live-build debootstrap xorriso squashfs-tools
cd "$WORK"
lb config --mode debian --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas 'main contrib non-free non-free-firmware' --apt-recommends false --debian-installer none --iso-volume HUNG_AI_OS_091 --bootappend-live 'boot=live components username=hung live-config.nocomponents=lightdm timezone=Asia/Ho_Chi_Minh'
mkdir -p config/package-lists config/includes.chroot/opt/hung-ai/app config/includes.chroot/opt/hung-ai/systemd config/includes.chroot/usr/local/bin config/includes.chroot/etc/hung-ai config/hooks/normal
cat >config/package-lists/hung-ai.list.chroot <<'EOF'
python3
ca-certificates
curl
sudo
network-manager
firmware-iwlwifi
firmware-realtek
firmware-atheros
firmware-amd-graphics
firmware-misc-nonfree
alsa-utils
xserver-xorg
xserver-xorg-input-libinput
x11-xserver-utils
x11-utils
xauth
openbox
lightdm
lightdm-gtk-greeter
chromium
chromium-sandbox
dbus-x11
fonts-noto-core
EOF
cp "$ROOT"/app/*.py "$ROOT"/app/index.html config/includes.chroot/opt/hung-ai/app/
cp "$ROOT"/systemd/*.service config/includes.chroot/opt/hung-ai/systemd/
cp "$ROOT"/{setup-model.sh,setup-voice.sh,setup-vision.sh,requirements-voice.txt,requirements-vision.txt} config/includes.chroot/opt/hung-ai/
chmod +x config/includes.chroot/opt/hung-ai/*.sh
cp "$ROOT/config.json" config/includes.chroot/etc/hung-ai/
mkdir -p config/includes.chroot/opt/hung-ai/kiosk
cp "$ROOT"/kiosk/* config/includes.chroot/opt/hung-ai/kiosk/
install -m 0755 "$ROOT/kiosk/hung-ai-audio-devices.sh" config/includes.chroot/usr/local/bin/hung-ai-audio-devices
printf '#!/bin/sh\nexec /usr/bin/python3 /opt/hung-ai/app/cli.py "$@"\n' >config/includes.chroot/usr/local/bin/hung-ai
chmod +x config/includes.chroot/usr/local/bin/hung-ai
cat >config/hooks/normal/0900-hung-ai.hook.chroot <<'EOF'
#!/bin/sh
set -eu
getent group hungai >/dev/null || groupadd --system hungai
id hungai >/dev/null 2>&1 || useradd --system --gid hungai --home-dir /var/lib/hung-ai --shell /usr/sbin/nologin hungai
install -d -o hungai -g hungai -m 0700 /var/lib/hung-ai
install -m 0644 /opt/hung-ai/systemd/*.service /etc/systemd/system/
bash /opt/hung-ai/kiosk/install-files.sh
systemctl enable hung-ai.service NetworkManager.service lightdm.service
systemctl set-default graphical.target
printf '\nHUNG AI OS 0.9.1 — KIOSK LIVE PREVIEW. Ctrl+Alt+F2 for terminal. No disk installer.\n' >>/etc/issue
EOF
chmod +x config/hooks/normal/0900-hung-ai.hook.chroot
lb build
ISO=$(find "$WORK" -maxdepth 1 -name '*.iso' -print -quit)
[[ -n $ISO && -s $ISO ]]
mkdir -p "$ROOT/dist"
cp "$ISO" "$ROOT/dist/HungAI-OS-v0.9.1-live-amd64.iso"
cd "$ROOT/dist"
sha256sum HungAI-OS-v0.9.1-live-amd64.iso >SHA256SUMS.txt
