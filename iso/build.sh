#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 && $(uname -m) == x86_64 ]] || { echo 'Build as root in Debian 13 amd64'; exit 1; }
. /etc/os-release
[[ $ID == debian && $VERSION_ID == 13 ]] || exit 1
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d /var/tmp/hung-ultra-build.XXXXXX)
apt-get update
apt-get install -y --no-install-recommends python3 live-build debootstrap xorriso squashfs-tools isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin mtools dosfstools
cd "$WORK"
lb config --mode debian --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas 'main contrib non-free non-free-firmware' --apt-recommends false --debian-installer none --iso-volume HUNG_AI_ULTRA --bootappend-live 'boot=live components username=hung live-config.nocomponents=lightdm timezone=Asia/Ho_Chi_Minh'
D=config/includes.chroot
mkdir -p config/package-lists "$D/opt/hung-ai/app" "$D/opt/hung-ai/ultra" "$D/etc/hung-ai" "$D/etc/systemd/system" "$D/etc/X11/xorg.conf.d" "$D/etc/lightdm/lightdm.conf.d" "$D/etc/systemd/system/lightdm.service.d" "$D/usr/share/xsessions" "$D/usr/local/bin" "$D/usr/local/sbin" "$D/usr/share/applications" config/hooks/normal
cat >config/package-lists/hung-ultra.list.chroot <<'EOF'
python3
python3-venv
ca-certificates
curl
sudo
user-setup
locales
libpam-systemd
dbus-user-session
network-manager
network-manager-gnome
wpasupplicant
iw
rfkill
wireless-regdb
pciutils
usbutils
firmware-brcm80211
firmware-mediatek
firmware-iwlwifi
firmware-realtek
firmware-atheros
firmware-amd-graphics
firmware-misc-nonfree
alsa-utils
alsa-ucm-conf
firmware-intel-sound
firmware-sof-signed
pipewire-audio
wireplumber
pipewire-pulse
pulseaudio-utils
pavucontrol
bluez
blueman
libspa-0.2-bluetooth
brightnessctl
libportaudio2
libasound2-plugins
xserver-xorg
xserver-xorg-input-libinput
libinput-tools
xinput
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
tint2
pcmanfm
gvfs
udisks2
lxpolkit
lxappearance
adwaita-icon-theme
xterm
zenity
e2fsprogs
ntfs-3g
zstd
zram-tools
EOF
cp "$ROOT"/app/*.py "$ROOT"/app/index.html "$D/opt/hung-ai/app/"
cp "$ROOT"/ultra/* "$D/opt/hung-ai/ultra/"
cp "$ROOT/config.json" "$D/etc/hung-ai/config.json"
python3 - "$D/etc/hung-ai/config.json" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);cfg=json.loads(p.read_text());cfg.update(model='qwen3:1.7b',tts_engine='nano_trucly',tts_speed=.9);p.write_text(json.dumps(cfg,indent=2)+'\n')
PY
install -m 0644 "$ROOT/systemd/hung-ai.service" "$D/etc/systemd/system/"
install -m 0644 "$ROOT"/ultra/*.service "$D/etc/systemd/system/"
install -m 0644 "$ROOT/ultra/90-touchpad.conf" "$D/etc/X11/xorg.conf.d/90-touchpad.conf"
install -m 0755 "$ROOT/ultra/hardware-check.sh" "$D/usr/local/bin/hung-hardware-check"
install -m 0755 "$ROOT/ultra/session.sh" "$D/usr/local/bin/hung-ultra-session"
install -m 0755 "$ROOT/ultra/open-ai.sh" "$D/usr/local/bin/hung-open-ai"
install -m 0755 "$ROOT/ultra/storage.sh" "$D/usr/local/sbin/hung-ai-storage"
install -m 0755 "$ROOT/ultra/setup.sh" "$D/usr/local/sbin/hung-ai-setup"
install -m 0755 "$ROOT/ultra/setup-user.sh" "$D/opt/hung-ai/ultra/setup-user.sh"
install -m 0755 "$ROOT/ultra/boot-check.sh" "$D/opt/hung-ai/ultra/boot-check.sh"
install -m 0644 "$ROOT/ultra/session.desktop" "$D/usr/share/xsessions/hung-ultra.desktop"
install -m 0644 "$ROOT/ultra/90-ultra.conf" "$D/etc/lightdm/lightdm.conf.d/90-ultra.conf"
printf '[Unit]\nAfter=live-config.service hung-ultra-audio-directory.service\nRequires=live-config.service hung-ultra-audio-directory.service\n' >"$D/etc/systemd/system/lightdm.service.d/hung-live.conf"
for file in ai files wifi audio bluetooth hardware storage setup terminal power; do
  install -m 0644 "$ROOT/ultra/$file.desktop" "$D/usr/share/applications/hung-$file.desktop"
done
cat >config/hooks/normal/0900-hung-ultra.hook.chroot <<'EOF'
#!/bin/sh
set -eu
# Fixed IDs keep permissions stable across builds. Fail on collisions.
getent group hungai >/dev/null || groupadd --gid 950 hungai
id hungai >/dev/null 2>&1 || useradd --uid 950 --gid hungai --home-dir /var/lib/hung-ai --shell /usr/sbin/nologin hungai
test "$(id -u hungai)" = 950
test "$(id -g hungai)" = 950
install -d -o hungai -g hungai -m 0700 /var/lib/hung-ai
# Test Core using the actual Debian Python interpreter and service UID.
runuser -u hungai -- /usr/bin/python3 - <<'PY'
import sys,tempfile,json
sys.path.insert(0,'/opt/hung-ai/app')
from core import Core
with tempfile.TemporaryDirectory() as data:
    cfg=json.load(open('/etc/hung-ai/config.json',encoding='utf-8'))
    c=Core(data,cfg)
    assert c.execute('Mấy giờ rồi?')['kind']=='action'
    assert c.execute('Nhắc tôi sau 1 phút uống nước')['kind']=='action'
print('HUNG_ULTRA_CORE_CHROOT_OK')
PY
install -d -m 0755 /etc/systemd/system/hung-ai.service.d
printf '[Service]\nEnvironment=HUNG_SPEAKER_ONLY=1\nEnvironment=HUNG_AUDIO_BRIDGE=1\nSupplementaryGroups=audio\n' >/etc/systemd/system/hung-ai.service.d/ultra.conf
install -d -m 0700 /mnt/hung-physical /mnt/hung-volume
printf 'ALGO=lz4\nPERCENT=25\n' >/etc/default/zramswap
python3 /opt/hung-ai/ultra/merge-openbox.py /etc/xdg/openbox/rc.xml /opt/hung-ai/ultra/rc.xml /opt/hung-ai/ultra/merged-rc.xml
systemctl enable hung-ai.service NetworkManager.service lightdm.service bluetooth.service hung-ultra-audio-directory.service hung-ultra-boot-check.service
systemctl set-default graphical.target
EOF
chmod 0755 config/hooks/normal/0900-hung-ultra.hook.chroot
lb build
ISO=$(find "$WORK" -maxdepth 1 -name '*.iso' -print -quit)
[[ -n $ISO && -s $ISO ]]
# Fail if the ISO is larger than 4 GiB. Models are deliberately not included.
[[ $(stat -c %s "$ISO") -le 4294967296 ]] || { echo 'ISO exceeds 4 GiB target'; exit 1; }
mkdir -p "$ROOT/dist"
cp "$ISO" "$ROOT/dist/HungAI-OS-Ultra-Lite-v0.14-preview-amd64.iso"
cd "$ROOT/dist"
sha256sum HungAI-OS-Ultra-Lite-v0.14-preview-amd64.iso > SHA256SUMS.txt
