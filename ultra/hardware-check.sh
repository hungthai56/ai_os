#!/bin/sh
# Read-only local diagnostics; no Wi-Fi credentials, no microphone recording.
printf '\n=== PCI hardware / drivers ===\n'; lspci -nnk
printf '\n=== USB ===\n'; lsusb
printf '\n=== Network ===\n'; nmcli -t -f DEVICE,TYPE,STATE device; rfkill list
printf '\n=== Audio ===\n'; aplay -l; pactl info; pactl list short sinks
printf '\n=== Touchpad / pointer ===\n'; xinput list
printf '\n=== Bluetooth ===\n'; bluetoothctl list
printf '\n=== Brightness ===\n'; brightnessctl -l
printf '\n=== AI audio bridge ===\n'; test -S /run/hung-audio/bridge.sock && echo 'Socket present' || echo 'Not ready'
