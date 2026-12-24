#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
ROOT=$(cd "$(dirname "$0")" && pwd)
if ! id hungkiosk >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash --user-group hungkiosk
fi
# Do not reuse an administrative account as kiosk.
if id -nG hungkiosk | tr ' ' '\n' | grep -Eq '^(sudo|adm|wheel|root)$'; then
  echo 'Refusing privileged hungkiosk account'; exit 1
fi
install -d /usr/share/xsessions /etc/lightdm/lightdm.conf.d
install -m 0755 "$ROOT/hung-ai-kiosk.sh" /usr/local/bin/hung-ai-kiosk
install -m 0644 "$ROOT/hung-ai.desktop" /usr/share/xsessions/hung-ai.desktop
install -m 0644 "$ROOT/90-hung-ai.conf" /etc/lightdm/lightdm.conf.d/90-hung-ai.conf
