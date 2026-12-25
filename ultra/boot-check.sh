#!/bin/sh
set -eu
# Use the serial port only when explicitly running the QEMU smoke test.
grep -qw hung.ultra.smoke /proc/cmdline || exit 0
exec >/dev/ttyS0 2>&1
echo 'HUNG_ULTRA_SMOKE_BEGIN'
for i in $(seq 1 150); do
  if curl -fsS --max-time 2 http://127.0.0.1:8765/api/health >/dev/null &&
    id hung >/dev/null 2>&1 && pgrep -u hung -x openbox >/dev/null &&
    pgrep -u hung -x chromium >/dev/null && pgrep -u hung -x tint2 >/dev/null; then
    echo 'HUNG_ULTRA_READY'
    exit 0
  fi
  sleep 1
done
echo 'HUNG_ULTRA_DIAGNOSTICS'
getent passwd hung || true
curl -sS --max-time 3 http://127.0.0.1:8765/api/health || true
ps -eo user,comm | grep -E 'hung|openbox|chromium|tint2|lightdm|Xorg' || true
journalctl -b -u live-config.service -u lightdm.service -u hung-ai.service --no-pager -n 100 || true
for f in /var/log/lightdm/lightdm.log /var/log/lightdm/x-0.log /home/hung/.xsession-errors; do
  if [ -f "$f" ]; then echo "=== $f ==="; tail -60 "$f"; fi
done
echo 'HUNG_ULTRA_FAILED'
exit 1
