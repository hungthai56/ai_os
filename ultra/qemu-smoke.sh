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
# Grant only the current CI user KVM access when the runner offers the device.
if [[ -c /dev/kvm && ! -w /dev/kvm && $EUID != 0 ]]; then
  sudo chown "$(id -u):$(id -g)" /dev/kvm || true
fi
machine=(-accel tcg,thread=multi -cpu max)
if [[ -r /dev/kvm && -w /dev/kvm ]]; then machine=(-accel kvm -cpu host); fi
echo "QEMU: ${machine[*]}"
: >ultra-boot.log
: >ultra-smoke.log
qemu-system-x86_64 "${machine[@]}" -m 4096 -smp 2 -cdrom "$iso" -kernel "$kernel" -initrd "$initrd" \
  -append 'boot=live components username=hung live-config.nocomponents=lightdm timezone=Asia/Ho_Chi_Minh console=tty0 console=ttyS0,115200n8 systemd.mask=serial-getty@ttyS0.service hung.ultra.smoke' \
  -display none -serial file:ultra-boot.log -no-reboot -nic none -vga std \
  -monitor "unix:$tmp/monitor,server=on,wait=off" \
  -device virtio-serial-pci -chardev file,id=hungsmoke,path=ultra-smoke.log \
  -device virtserialport,chardev=hungsmoke,name=org.hungai.smoke &
pid=$!
capture(){
  python3 - "$tmp/monitor" "$(pwd)/ultra-screen.ppm" <<'PY' || true
import socket,sys
try:
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(3)
        s.connect(sys.argv[1]); s.recv(4096)
        s.sendall(('screendump '+sys.argv[2]+'\n').encode())
        s.recv(4096)
except OSError as e:print('Screenshot unavailable:',e)
PY
}
# Host deadline is independent of guest emulation speed.
for i in $(seq 1 360); do
  if grep -q '^HUNG_ULTRA_READY' ultra-smoke.log || grep -q '^HUNG_ULTRA_READY' ultra-boot.log; then
    cat ultra-smoke.log; capture
    echo 'Live desktop and Core smoke check passed'; exit 0
  fi
  if grep -q '^HUNG_ULTRA_FAILED' ultra-smoke.log || grep -q '^HUNG_ULTRA_FAILED' ultra-boot.log; then
    capture; cat ultra-smoke.log; tail -120 ultra-boot.log; exit 1
  fi
  if ! kill -0 "$pid" 2>/dev/null; then cat ultra-smoke.log; tail -120 ultra-boot.log; exit 1; fi
  if ((i%30==0)); then echo "Boot progress ($i/360)"; tail -15 ultra-smoke.log; fi
  sleep 3
done
capture
cat ultra-smoke.log
tail -120 ultra-boot.log
exit 1
