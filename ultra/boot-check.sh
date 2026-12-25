#!/bin/sh
set -eu
grep -qw hung.ultra.smoke /proc/cmdline || exit 0
# Dedicated virtio channel: no competing login/getty terminal control.
modprobe virtio_console 2>/dev/null || true
port=/dev/virtio-ports/org.hungai.smoke
for n in $(seq 1 15); do
  [ ! -c "$port" ] || break
  sleep 1
done
[ -c "$port" ] || port=/dev/ttyS0
exec >"$port" 2>&1
echo 'HUNG_ULTRA_SMOKE_BEGIN'
snapshot() {
  echo "=== status at $(cut -d ' ' -f1 /proc/uptime)s ==="
  getent passwd hung || true
  systemctl show -p ActiveState -p SubState -p Result hung-ai.service lightdm.service --no-pager || true
  curl -sS --max-time 3 http://127.0.0.1:8765/api/health || true
  echo
  ps -eo user,comm | grep -E 'hung|openbox|chromium|tint2|lightdm|Xorg' || true
}
for i in $(seq 1 120); do
  case $i in 1|5|15|30|60|90) snapshot;; esac
  if curl -fsS --max-time 2 http://127.0.0.1:8765/api/health >/dev/null 2>&1 &&
    id hung >/dev/null 2>&1 && pgrep -u hung -x openbox >/dev/null &&
    pgrep -u hung -x chromium >/dev/null && pgrep -u hung -x tint2 >/dev/null &&
    test -S /run/hung-audio/bridge.sock &&
    curl -fsS --max-time 3 http://127.0.0.1:8765/ | grep -q 'HUNG AI OS'; then
    snapshot
    echo 'HUNG_ULTRA_READY'
    exit 0
  fi
  sleep 2
done
echo 'HUNG_ULTRA_DIAGNOSTICS'
snapshot
journalctl -b -u live-config.service -u lightdm.service -u hung-ai.service --no-pager -n 100 || true
for f in /var/log/lightdm/lightdm.log /var/log/lightdm/x-0.log /home/hung/.xsession-errors /home/hung/.local/state/hung-ultra/session.log; do
  if [ -f "$f" ]; then echo "=== $f ==="; tail -80 "$f"; fi
done
echo 'HUNG_ULTRA_FAILED'
exit 1
