#!/bin/sh
# Runs as unprivileged kiosk user. Never disable Chromium sandbox.
set -eu
[ "$(id -u)" != 0 ] || { echo "Refusing root kiosk"; exit 1; }
export XDG_CURRENT_DESKTOP=HungAI
xsetroot -solid '#10151c' || true
xset s 600 600 || true
xset +dpms || true
xset dpms 0 0 900 || true
openbox &
wm=$!
profile=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/hung-ai-browser.XXXXXX")
python3 /opt/hung-ai/app/kiosk_media.py "$profile" &
media_pid=$!
cleanup() { kill "$media_pid" "$wm" 2>/dev/null || true; wait "$media_pid" 2>/dev/null || true; rm -rf -- "$profile"; }
trap cleanup EXIT
trap 'exit 0' HUP INT TERM
while :; do
  if ! curl -fsS --max-time 2 http://127.0.0.1:8765/api/status >/dev/null; then
    xmessage -center -timeout 5 'HUNG AI OS — starting Core. For recovery use Ctrl+Alt+F2.' || sleep 3
    continue
  fi
  chromium --kiosk --no-first-run --no-default-browser-check --disable-sync --disable-background-networking --disable-session-crashed-bubble --user-data-dir="$profile" http://127.0.0.1:8765/ || true
  sleep 3
done
