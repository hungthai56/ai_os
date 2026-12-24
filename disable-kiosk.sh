#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
rm -f /etc/lightdm/lightdm.conf.d/90-hung-ai.conf
systemctl set-default multi-user.target
systemctl disable lightdm.service
echo 'Kiosk disabled for next boot. Reboot manually. Data and installed packages are preserved.'
