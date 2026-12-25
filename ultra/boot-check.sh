#!/bin/sh
set -eu
for i in $(seq 1 150); do
  if curl -fsS --max-time 2 http://127.0.0.1:8765/api/health >/dev/null &&
    pgrep -u hung -x openbox >/dev/null && pgrep -u hung -x chromium >/dev/null && pgrep -u hung -x tint2 >/dev/null; then
    echo 'HUNG_ULTRA_READY'
    [ ! -c /dev/ttyS0 ] || printf 'HUNG_ULTRA_READY\n' >/dev/ttyS0
    exit 0
  fi
  sleep 1
done
exit 1
