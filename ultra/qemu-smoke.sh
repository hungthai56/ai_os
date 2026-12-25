#!/usr/bin/env bash
set -euo pipefail
iso=$(realpath "$1")
tmp=$(mktemp -d)
pid=''
cleanup(){ if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; chmod -R u+rwX "$tmp" 2>/dev/null || true; rm -rf "$tmp"; }
trap cleanup EXIT
# Direct kernel boot checks live root and desktop, not firmware/bootloader.
xorriso -osirrox on -indev "$iso" -extract /live "$tmp/live" >/dev/null 2>&1
kernel=$(find "$tmp/live" -name 'vmlinuz*' -type f -print -quit)
initrd=$(find "$tmp/live" -name 'initrd*' -type f -print -quit)
[[ -s $kernel && -s $initrd ]]
accel=tcg
[[ ! -r /dev/kvm || ! -w /dev/kvm ]] || accel=kvm
qemu-system-x86_64 -accel "$accel" -m 4096 -smp 2 -cdrom "$iso" -kernel "$kernel" -initrd "$initrd" -append 'boot=live components username=hung live-config.nocomponents=lightdm timezone=Asia/Ho_Chi_Minh console=tty0 console=ttyS0,115200n8 hung.ultra.smoke' -display none -serial file:ultra-boot.log -no-reboot -nic user -vga std &
pid=$!
for i in $(seq 1 270); do
  if grep -q HUNG_ULTRA_READY ultra-boot.log 2>/dev/null; then echo 'Live desktop and Core smoke check passed'; exit 0; fi
  if grep -q HUNG_ULTRA_FAILED ultra-boot.log 2>/dev/null; then tail -180 ultra-boot.log; exit 1; fi
  kill -0 "$pid" 2>/dev/null || exit 1
  sleep 2
done
tail -180 ultra-boot.log || true
exit 1
