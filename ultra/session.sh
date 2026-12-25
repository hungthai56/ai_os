#!/bin/sh
set -eu
[ "$(id -u)" != 0 ] || exit 1
if grep -qw hung.ultra.smoke /proc/cmdline; then
  mkdir -p "$HOME/.local/state/hung-ultra"
  exec >>"$HOME/.local/state/hung-ultra/session.log" 2>&1
  echo 'Starting desktop session'
fi
export XDG_CURRENT_DESKTOP=HungAI
export GTK_THEME=Adwaita:dark
export XDG_DATA_DIRS=/usr/local/share:/usr/share
mkdir -p "$HOME/.config/openbox"
cp /opt/hung-ai/ultra/menu.xml "$HOME/.config/openbox/menu.xml"
cp /opt/hung-ai/ultra/merged-rc.xml "$HOME/.config/openbox/rc.xml"
xsetroot -solid '#111419' || true
xset s 600 600 || true
xset +dpms || true
xset dpms 0 0 900 || true
# Use one temporary browser profile for AI and web actions.
profile="$HOME/.cache/hung-browser"
mkdir -p "$profile"
lxpolkit &
nm-applet &
# PipeWire is a per-desktop-session service; never run it as root.
systemctl --user start pipewire.socket pipewire-pulse.socket wireplumber.service || true
python3 /opt/hung-ai/app/linux_audio.py --serve &
tint2 -c /opt/hung-ai/ultra/tint2rc &
python3 /opt/hung-ai/app/kiosk_media.py "$profile" &
# Start browser only after Openbox has a chance to manage windows.
(
  for i in $(seq 1 60); do
    if curl -fsS --max-time 2 http://127.0.0.1:8765/api/health >/dev/null; then
      exec /usr/local/bin/hung-open-ai
    fi
    sleep 1
  done
  xmessage -center 'Hung AI Core chưa sẵn sàng. Mở Terminal để kiểm tra.'
) &
exec openbox --config-file "$HOME/.config/openbox/rc.xml"
