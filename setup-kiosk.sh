#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run sudo bash setup-kiosk.sh'; exit 1; }
ROOT=$(cd "$(dirname "$0")" && pwd)
. /etc/os-release
[[ ${ID:-} == debian && ${VERSION_ID:-} =~ ^(12|13)$ ]] || exit 1
[[ -f /etc/systemd/system/hung-ai.service && -d /run/systemd/system ]] || { echo 'Install Hung AI Core first'; exit 1; }
if [[ -s /etc/X11/default-display-manager ]] && [[ $(cat /etc/X11/default-display-manager) != /usr/sbin/lightdm ]]; then
  echo 'Existing display manager detected. Use dedicated Debian Minimal; nothing changed.'; exit 1
fi
if [[ -f /etc/lightdm/lightdm.conf ]] && grep -Eq '^[[:space:]]*(autologin-user|autologin-session|user-session)[[:space:]]*=' /etc/lightdm/lightdm.conf; then
  echo 'Existing LightDM session settings detected. Review manually; nothing changed.'; exit 1
fi
echo 'This installs a graphical kiosk and enables graphical boot. It does not format disks.'
echo 'Local physical users can access Hung AI data. Use only on a dedicated trusted laptop.'
read -r -p 'Enable kiosk autologin on this machine? [y/N] ' ok
[[ $ok == y || $ok == Y ]] || exit 1
apt-get update
apt-get install -y --no-install-recommends xserver-xorg xserver-xorg-input-libinput x11-xserver-utils x11-utils xauth openbox lightdm lightdm-gtk-greeter chromium chromium-sandbox dbus-x11 fonts-noto-core network-manager
bash "$ROOT/kiosk/install-files.sh"
systemctl enable lightdm.service hung-ai.service
systemctl set-default graphical.target
echo 'Kiosk enabled. Reboot manually when ready. Ctrl+Alt+F2 gives a recovery terminal.'
echo 'Disable kiosk: sudo bash disable-kiosk.sh (from repo).'
