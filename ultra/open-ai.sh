#!/bin/sh
[ "$(id -u)" != 0 ] || exit 1
exec chromium --no-first-run --no-default-browser-check --disable-sync --disable-background-networking --disable-session-crashed-bubble --user-data-dir="$HOME/.cache/hung-browser" --app=http://127.0.0.1:8765/
