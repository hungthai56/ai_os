#!/usr/bin/env bash
# Mount only explicitly selected partitions. Never format a block device.
set -euo pipefail
[[ $EUID == 0 && -d /run/live ]] || { echo 'Use sudo from Hung AI Live USB.'; exit 1; }
DATA=/var/lib/hung-ai
PHYS=/mnt/hung-physical
VOL=/mnt/hung-volume
if mountpoint -q "$DATA"; then echo 'HDD data already attached. Reboot to select another disk.'; df -h "$DATA"; exit 0; fi
if mountpoint -q "$PHYS" || mountpoint -q "$VOL"; then echo 'Previous attachment incomplete. Reboot before retrying.'; exit 1; fi
echo 'HUNG AI OS — HDD data setup (does not format physical disks)'
echo 'Select an existing, unmounted ext4 or NTFS partition. Close file manager windows using it first.'
lsblk -o NAME,SIZE,FSTYPE,UUID,LABEL,MOUNTPOINTS,MODEL
read -r -p 'Enter partition UUID exactly (or Enter to cancel): ' uuid
[[ -n $uuid && $uuid =~ ^[A-Za-z0-9-]+$ ]] || exit 1
dev=$(readlink -f "/dev/disk/by-uuid/$uuid")
[[ -b $dev && $(lsblk -dn -o TYPE "$dev") == part ]] || { echo 'Not a partition'; exit 1; }
[[ $(blkid -s UUID -o value "$dev") == "$uuid" ]] || exit 1
boot=$(findmnt -nro SOURCE /run/live/medium || true)
[[ -b $boot ]] || { echo 'Cannot identify boot medium; refusing to mount.'; exit 1; }
boot=$(readlink -f "$boot")
[[ $dev != "$boot" ]] || exit 1
parent=$(lsblk -dn -o PKNAME "$dev")
bootparent=$(lsblk -dn -o PKNAME "$boot")
[[ -n $parent && $parent != "$bootparent" && "/dev/$parent" != "$boot" ]] || { echo 'Boot disk cannot be used.'; exit 1; }
if findmnt -rn -S "$dev" >/dev/null; then echo 'Partition already mounted. Unmount it normally first.'; exit 1; fi
fs=$(blkid -s TYPE -o value "$dev")
[[ $fs == ext4 || $fs == ntfs ]] || { echo 'Only ext4 and NTFS supported; no changes made.'; exit 1; }
echo "Selected $dev ($fs) UUID=$uuid"
echo 'A dedicated data directory or a new container FILE will be used. Existing files are not migrated.'
echo 'Temporary live-session chat history will not be merged into HDD data.'
read -r -p 'Type ATTACH to continue: ' ok
[[ $ok == ATTACH ]] || exit 1
install -d -m 0700 "$PHYS" "$VOL"
attached=0
cleanup() {
  if [[ $attached == 0 ]]; then
    mountpoint -q "$DATA" && umount "$DATA" || true
    mountpoint -q "$VOL" && umount "$VOL" || true
    mountpoint -q "$PHYS" && umount "$PHYS" || true
    systemctl start hung-ai.service || true
  fi
}
trap cleanup EXIT
if [[ $fs == ext4 ]]; then
  mount -t ext4 -o rw,nosuid,nodev "$dev" "$PHYS"
  store="$PHYS/HungAI-Data"
else
  # No force/hibernation override, no physical partition formatting.
  mount -t ntfs-3g -o rw,nosuid,nodev,noexec,uid=0,gid=0,umask=077 "$dev" "$PHYS"
  [[ $(findmnt -nro OPTIONS "$PHYS") == rw,* || $(findmnt -nro OPTIONS "$PHYS") == *,rw,* ]] || { echo 'NTFS is read-only. Shut down Windows fully.'; exit 1; }
  img="$PHYS/HungAI-Data.ext4"
  if [[ ! -e $img && ! -L $img ]]; then
    df -h "$PHYS"
    read -r -p 'Size for NEW data container in GiB [24; min 16, max 128]: ' size
    size=$(printf '%s' "$size"); [[ -n $size ]] || size=24
    [[ $size =~ ^[0-9]{2,3}$ ]] && ((10#$size>=16 && 10#$size<=128)) || exit 1
    free=$(df --output=avail -B1 "$PHYS" | tail -1 | tr -d ' ')
    (( free > (10#$size+2)*1024*1024*1024 )) || { echo 'Not enough free disk space.'; exit 1; }
    echo "This creates only the new file $img ($size GiB)."
    read -r -p 'Type CREATE-FILE to continue: ' ok
    [[ $ok == CREATE-FILE ]] || exit 1
    # Exclusive file creation: never replace an existing file or symlink.
    (set -o noclobber; : >"$img")
    [[ -f $img && ! -L $img && ! -b $img ]] || exit 1
    if ! fallocate -l "${size}G" "$img"; then
      # Some NTFS drivers lack fallocate; allocate only this confirmed new file.
      dd if=/dev/zero of="$img" bs=16M count=$((10#$size*64)) conv=notrunc status=progress
    fi
    mkfs.ext4 -F -L HUNGDATA "$img"
  fi
  [[ -f $img && ! -L $img && $(blkid -p -s TYPE -o value "$img") == ext4 && $(blkid -p -s LABEL -o value "$img") == HUNGDATA ]] || { echo 'Existing file is not a recognized HungAI container. Nothing overwritten.'; exit 1; }
  mount -t ext4 -o loop,rw,nosuid,nodev "$img" "$VOL"
  store="$VOL/HungAI-Data"
fi
if [[ ! -e $store && ! -L $store ]]; then install -d -o hungai -g hungai -m 0700 "$store"; fi
[[ -d $store && ! -L $store && $(stat -c %u:%g "$store") == 950:950 && $(stat -c %a "$store") == 700 ]] || { echo 'Existing directory has unexpected ownership/permissions. Refusing to modify.'; exit 1; }
systemctl stop hung-ultra-speaker.service hung-ultra-ollama.service hung-ai.service
mount --bind "$store" "$DATA"
attached=1
systemctl start hung-ai.service
if [[ -x "$DATA/runtime/ollama/bin/ollama" ]]; then systemctl start hung-ultra-ollama.service; fi
if [[ -x "$DATA/runtime/voice/bin/python" && -f "$DATA/runtime/voice-ready" ]]; then systemctl start hung-ultra-speaker.service; fi
echo 'HDD attached. Existing AI data is available. Run Cài AI và giọng đọc if needed.'
df -h "$DATA"
