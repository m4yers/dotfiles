#!/usr/bin/env bash

# VeraCrypt file containers.
#
# Containers:
#   crypt-create <path> <size>   create a container (size like 500M, 4G)
#   crypt-replace <path>         recreate an existing container, same size
#                                (prompts; old contents are lost)
#   crypt-mount <path>           mount; mount point is the file name under
#                                /Volumes (macOS) or /media/$USER (Linux)
#   crypt-umount <path>          dismount one, by file or mount point
#   crypt-umount-all             dismount every mounted container
#   crypt-list                   list mounted containers
#
# Drives:
#   crypt-util-list-drives       list external physical drives
#   crypt-util-format-drive <dev> <name>
#                                erase an external drive and format it exFAT
#                                with name (1-11 chars); prompts before erase
#
# Attached containers:
#   crypt-attached-create <carrier> <size>
#                                append a new container to carrier in place
#   crypt-attached-mount <file>  mount the container for the entered marker
#   crypt-attached-umount <file> dismount it and detach its backing device
#                                (use this, not crypt-umount, or the mapped
#                                device stays attached and pins the carrier)
#   crypt-attached-drop <file>   remove the container and marker, truncating
#                                the file back to the carrier

_crypt_bin() {
  local app=/Applications/VeraCrypt.app/Contents/MacOS/VeraCrypt
  if [[ -x $app ]]; then
    "$app" --text "$@"
  else
    veracrypt --text "$@"
  fi
}

_crypt_mount_root() {
  if is_mac; then
    echo /Volumes
  else
    echo /media/$USER
  fi
}

# _crypt_is_mounted <mount-point>   true if something is mounted there.
# VeraCrypt's mount/dismount exit codes are unreliable on fuse-t, so callers
# verify the real mount table instead of trusting them.
_crypt_is_mounted() {
  mount | grep -qF " on $1 "
}

# _crypt_list_count   number of VeraCrypt volumes currently mounted
_crypt_list_count() {
  _crypt_bin --list 2>/dev/null | grep -cE '^[0-9]+:'
}

# _crypt_dismount <veracrypt-target> <mount-point>   dismount and verify,
# retrying the flaky fuse-t dismount; succeeds once the mount point is clear
_crypt_dismount() {
  local target=$1 mp=$2 i
  for i in 1 2 3; do
    _crypt_is_mounted "$mp" || return 0
    _crypt_bin --dismount "$target" >/dev/null 2>&1
    sleep 1
  done
  _crypt_is_mounted "$mp" && return 1 || return 0
}

# crypt-create <path> <size>   e.g. crypt-create /Volumes/USB/vault.hc 4G
# FAT (FAT32) so VeraCrypt formats it itself; no single file over 4G.
crypt-create() {
  [[ $# -eq 2 ]] || error "Usage: crypt-create <path> <size, e.g. 500M or 4G>" || return
  [[ ! -e $1 ]] || error "crypt-create: $1 already exists" || return
  _crypt_bin --create "$1" \
    --size="$2" \
    --volume-type=normal \
    --encryption=AES \
    --hash=SHA-512 \
    --filesystem=FAT \
    --pim=0 \
    --keyfiles="" \
    --random-source=/dev/urandom
}

# crypt-replace <path>   deletes the file and creates a container of the
# same size at the same path. The old contents are not kept.
crypt-replace() {
  [[ $# -eq 1 ]] || error "Usage: crypt-replace <path>" || return
  [[ -f $1 ]] || error "crypt-replace: $1 is not a regular file" || return
  local size
  if is_mac; then
    size=$(stat -f %z -- "$1")
  else
    size=$(stat -c %s -- "$1")
  fi
  local answer
  read -r -p "Delete $1 ($size bytes) and replace it with a container? [y/N] " answer
  if [[ $answer != [yY] ]]; then
    return 1
  fi
  rm -- "$1" && crypt-create "$1" "$size"
}

# _crypt_label_if_empty <mount-point> <name>   give an unlabeled FAT volume a
# name so it shows as <name> instead of "NO NAME". macOS only, best-effort:
# VeraCrypt's FAT formatter leaves the label blank. FAT labels are uppercase,
# <=11 chars.
_crypt_label_if_empty() {
  is_mac || return 0
  local mp=$1 cur label
  cur=$(diskutil info "$mp" 2>/dev/null | awk -F: '/Volume Name/{gsub(/^ +/,"",$2);print $2}')
  [[ -z $cur || $cur == "NO NAME" ]] || return 0
  label=$(echo "$2" | tr 'a-z' 'A-Z' | tr -cd 'A-Z0-9_-' | cut -c1-11)
  [[ -n $label ]] || return 0
  diskutil rename "$mp" "$label" >/dev/null 2>&1
}

# crypt-mount <path>   mounts vault.hc at /Volumes/vault
crypt-mount() {
  [[ $# -eq 1 ]] || error "Usage: crypt-mount <path>" || return
  [[ -f $1 ]] || error "crypt-mount: $1 not found" || return
  local base=$(basename -- "$1")
  local name=${base%.*}
  local mount_point="$(_crypt_mount_root)/$name"
  _crypt_bin --mount "$1" "$mount_point" --pim=0 --keyfiles="" --protect-hidden=no
  if _crypt_is_mounted "$mount_point"; then
    _crypt_label_if_empty "$mount_point" "$name"
    echo "Mounted $1 at $mount_point"
  else
    error "crypt-mount: failed to mount $1"
  fi
}

# crypt-umount <path>   accepts the container file or its mount point
crypt-umount() {
  [[ $# -eq 1 ]] || error "Usage: crypt-umount <path>" || return
  local mp=$1 b
  [[ -f $1 ]] && b=$(basename -- "$1") && mp="$(_crypt_mount_root)/${b%.*}"
  _crypt_dismount "$1" "$mp" || error "crypt-umount: failed to dismount $1" || return
  echo "Dismounted $1"
}

crypt-umount-all() {
  local i
  for i in 1 2 3; do
    _crypt_bin --dismount >/dev/null 2>&1
    [[ $(_crypt_list_count) -eq 0 ]] && return 0
    sleep 1
  done
  error "crypt-umount-all: some volumes still mounted"
}

crypt-list() {
  _crypt_bin --list
}

# crypt-util-list-drives   lists external physical drives
crypt-util-list-drives() {
  if is_mac; then
    diskutil list external physical
  else
    lsblk -o NAME,SIZE,MODEL,TRAN,RM,LABEL,MOUNTPOINT
  fi
}

_crypt_util_format_drive_mac() {
  local dev=$1 name=$2
  diskutil info "$dev" | grep -Eq 'Device Location:[[:space:]]+External' \
    || error "crypt-util-format-drive: $dev is not an external drive" || return
  local answer
  read -r -p "ERASE ALL DATA on $dev and format as exFAT named $name? [y/N] " answer
  if [[ $answer != [yY] ]]; then
    return 1
  fi
  diskutil eraseDisk ExFAT "$name" MBR "$dev"
}

_crypt_util_format_drive_linux() {
  local dev=$1 name=$2
  local rm tran
  rm=$(lsblk -dno RM "$dev" | tr -d ' ')
  tran=$(lsblk -dno TRAN "$dev" | tr -d ' ')
  [[ $rm == 1 || $tran == usb ]] \
    || error "crypt-util-format-drive: $dev is not an external drive" || return
  local answer
  read -r -p "ERASE ALL DATA on $dev and format as exFAT named $name? [y/N] " answer
  if [[ $answer != [yY] ]]; then
    return 1
  fi
  sudo umount "$dev"* 2>/dev/null
  sudo wipefs --all "$dev" \
    && sudo parted -s "$dev" mklabel msdos mkpart primary 1MiB 100% \
    && sudo mkfs.exfat -L "$name" "${dev}1"
}

# crypt-util-format-drive <device> <name>   erases the whole drive and
# formats it as exFAT with the given name. Only external drives are accepted.
# e.g. crypt-util-format-drive /dev/disk4 USB
crypt-util-format-drive() {
  [[ $# -eq 2 ]] \
    || error "Usage: crypt-util-format-drive <device, e.g. /dev/disk4 or /dev/sdb> <name>" \
    || return
  [[ -b $1 || -c $1 ]] || error "crypt-util-format-drive: $1 is not a device" || return
  [[ $2 =~ ^[A-Za-z0-9_-]{1,11}$ ]] \
    || error "crypt-util-format-drive: name must be 1-11 chars of A-Z a-z 0-9 _ -" \
    || return
  if is_mac; then
    _crypt_util_format_drive_mac "$@"
  else
    _crypt_util_format_drive_linux "$@"
  fi
}

# ---------------------------------------------------------------------------
# Attached (hidden) containers
#
# crypt-attached-create appends, in place, to a carrier file:
#   [ carrier ][ zero pad to 512 ][ 512-byte header ][ exFAT container ]
# The header starts with a marker (sha256 of a passphrase) so crypt-mount
# -attached can find the container again by scanning for that marker. The carrier keeps its original
# bytes, so it stays valid for formats that ignore trailing data (JPEG, MP4,
# PNG, ...). ZIP and other formats read from the end and will break.
#
# The container start is 512-byte aligned so the subsection can be mapped by
# tools that work in sectors (hdiutil on macOS, losetup on Linux).
# ---------------------------------------------------------------------------

# The marker is sha256(marker-passphrase), so a file cannot be identified as
# carrying a container without that passphrase. The passphrase is separate
# from the VeraCrypt volume password and is prompted, never passed as an
# argument, so it stays out of shell history and `ps`.

# _crypt_marker <passphrase>   hex sha256 of the passphrase, used as the marker
_crypt_marker() {
  printf '%s' "$1" | openssl dgst -sha256 | awk '{print $NF}'
}

# _crypt_read_marker   prompt for the marker passphrase, echo its marker
_crypt_read_marker() {
  local phrase
  read -rsp "Marker passphrase: " phrase; echo >&2
  [[ -n $phrase ]] || return 1
  _crypt_marker "$phrase"
}

# _crypt_marker_offset <file> <marker>   byte offset of the marker, or fails
_crypt_marker_offset() {
  local off
  off=$(LC_ALL=C grep -obaF "$2" "$1" 2>/dev/null | head -1 | cut -d: -f1)
  [[ -n $off ]] || return 1
  echo "$off"
}

# _crypt_abspath <path>   absolute path of an existing file
_crypt_abspath() {
  local d b
  d=$(cd -- "$(dirname -- "$1")" 2>/dev/null && pwd) || return 1
  b=$(basename -- "$1")
  echo "$d/$b"
}

# crypt-attached-create <carrier> <size>   append a marker + new exFAT
# container to <carrier> in place. Prompts for a marker passphrase, then the
# volume password. e.g. crypt-attached-create holiday.mp4 256M
crypt-attached-create() {
  [[ $# -eq 2 ]] || error "Usage: crypt-attached-create <carrier> <size, e.g. 256M or 4G>" || return
  [[ -f $1 ]] || error "crypt-attached-create: $1 is not a regular file" || return
  local carrier=$1 size=$2 marker
  marker=$(_crypt_read_marker) || error "crypt-attached-create: empty marker passphrase" || return
  ! _crypt_marker_offset "$carrier" "$marker" >/dev/null \
    || error "crypt-attached-create: $carrier already has a container for this passphrase" || return
  local tmp; tmp=$(mktemp -u) || return
  crypt-create "$tmp" "$size" || return
  local csize cur
  if is_mac; then
    csize=$(stat -f %z -- "$tmp"); cur=$(stat -f %z -- "$carrier")
  else
    csize=$(stat -c %s -- "$tmp"); cur=$(stat -c %s -- "$carrier")
  fi
  local pad=$(( (512 - cur % 512) % 512 ))
  [[ $pad -eq 0 ]] || dd if=/dev/zero bs=1 count="$pad" 2>/dev/null >> "$carrier"
  local hdr="$marker $csize"
  printf '%s\n' "$hdr" >> "$carrier"
  dd if=/dev/zero bs=1 count="$(( 512 - ${#hdr} - 1 ))" 2>/dev/null >> "$carrier"
  cat "$tmp" >> "$carrier" && rm -f "$tmp" \
    && echo "Attached a $size container to $carrier"
}

_crypt_attached_mount_mac() {
  local file=$1 coff=$2 csize=$3 mount_point=$4
  local dev
  dev=$(hdiutil attach -nomount -imagekey diskimage-class=CRawDiskImage \
    -section "$(( coff / 512 )),$(( csize / 512 ))" "$file" | awk 'NR==1{print $1}') \
    || error "crypt-attached-mount: hdiutil could not map $file" || return
  _crypt_bin --mount "$dev" "$mount_point" --pim=0 --keyfiles="" --protect-hidden=no
  if _crypt_is_mounted "$mount_point"; then
    echo "Mounted attached container from $file at $mount_point (device $dev)"
  else
    hdiutil detach "$dev" >/dev/null 2>&1
    error "crypt-attached-mount: mount failed, detached $dev"
  fi
}

_crypt_attached_mount_linux() {
  local file=$1 coff=$2 csize=$3 mount_point=$4
  local dev
  dev=$(sudo losetup --find --show --offset "$coff" --sizelimit "$csize" "$file") \
    || error "crypt-attached-mount: losetup could not map $file" || return
  _crypt_bin --mount "$dev" "$mount_point" --pim=0 --keyfiles="" --protect-hidden=no
  if _crypt_is_mounted "$mount_point"; then
    echo "Mounted attached container from $file at $mount_point (device $dev)"
  else
    sudo losetup -d "$dev" >/dev/null 2>&1
    error "crypt-attached-mount: mount failed, detached $dev"
  fi
}

# crypt-attached-mount <file>   prompt for the marker passphrase, find its
# marker in <file>, and mount the container that follows it.
crypt-attached-mount() {
  [[ $# -eq 1 ]] || error "Usage: crypt-attached-mount <file>" || return
  [[ -f $1 ]] || error "crypt-attached-mount: $1 not found" || return
  local file=$1 marker moff
  marker=$(_crypt_read_marker) || error "crypt-attached-mount: empty marker passphrase" || return
  moff=$(_crypt_marker_offset "$file" "$marker") \
    || error "crypt-attached-mount: no container for this passphrase in $file" || return
  local hdr csize
  hdr=$(dd if="$file" bs=1 skip="$moff" count=512 2>/dev/null | tr -d '\0')
  csize=$(echo "$hdr" | awk 'NR==1{print $2}')
  [[ $csize =~ ^[0-9]+$ ]] || error "crypt-attached-mount: bad attach header in $file" || return
  local coff=$(( moff + 512 ))
  local name; name=$(basename -- "$file"); name="${name%.*}-attached"
  local mount_point="$(_crypt_mount_root)/$name"
  if is_mac; then
    _crypt_attached_mount_mac "$file" "$coff" "$csize" "$mount_point"
  else
    _crypt_attached_mount_linux "$file" "$coff" "$csize" "$mount_point"
  fi
}

# _crypt_attached_devs_mac <abs-file>   every /dev node mapping that file
_crypt_attached_devs_mac() {
  hdiutil info 2>/dev/null | awk -v f="$1" '
    /^image-path/ { sub(/^image-path[ \t]*:[ \t]*/, ""); cur=$0 }
    /^\/dev\/disk/ { if (cur == f) print $1 }'
}

_crypt_attached_umount_mac() {
  local file=$1 mount_point=$2
  _crypt_dismount "$mount_point" "$mount_point" \
    || error "crypt-attached-umount: could not dismount $mount_point" || return
  local devs dev; devs=$(_crypt_attached_devs_mac "$file")
  [[ -n $devs ]] || error "crypt-attached-umount: no attached device for $file" || return
  for dev in $devs; do
    hdiutil detach "$dev" >/dev/null 2>&1 \
      || error "crypt-attached-umount: could not detach $dev" || return
  done
  echo "Detached attached container for $file"
}

_crypt_attached_umount_linux() {
  local file=$1 mount_point=$2
  _crypt_dismount "$mount_point" "$mount_point" \
    || error "crypt-attached-umount: could not dismount $mount_point" || return
  local devs dev; devs=$(sudo losetup -j "$file" | cut -d: -f1)
  [[ -n $devs ]] || error "crypt-attached-umount: no loop device for $file" || return
  for dev in $devs; do
    sudo losetup -d "$dev" \
      || error "crypt-attached-umount: could not detach $dev" || return
  done
  echo "Detached attached container for $file"
}

# crypt-attached-umount <file>   dismount the attached container's volume and
# detach the device that maps <file>. Reverses crypt-attached-mount.
crypt-attached-umount() {
  [[ $# -eq 1 ]] || error "Usage: crypt-attached-umount <file>" || return
  local file; file=$(_crypt_abspath "$1") \
    || error "crypt-attached-umount: $1 not found" || return
  local name; name=$(basename -- "$file"); name="${name%.*}-attached"
  local mount_point="$(_crypt_mount_root)/$name"
  if is_mac; then
    _crypt_attached_umount_mac "$file" "$mount_point"
  else
    _crypt_attached_umount_linux "$file" "$mount_point"
  fi
}

# crypt-attached-drop <file>   remove the attached container and its marker,
# truncating <file> back to the carrier. A short zero pad (<512 bytes) may
# remain, since the carrier's original size is not recorded.
crypt-attached-drop() {
  [[ $# -eq 1 ]] || error "Usage: crypt-attached-drop <file>" || return
  [[ -f $1 ]] || error "crypt-attached-drop: $1 not found" || return
  local file=$1 marker moff devs
  marker=$(_crypt_read_marker) || error "crypt-attached-drop: empty marker passphrase" || return
  moff=$(_crypt_marker_offset "$file" "$marker") \
    || error "crypt-attached-drop: no container for this passphrase in $file" || return
  if is_mac; then
    devs=$(_crypt_attached_devs_mac "$(_crypt_abspath "$file")")
  else
    devs=$(sudo losetup -j "$file" | cut -d: -f1)
  fi
  [[ -z $devs ]] \
    || error "crypt-attached-drop: $file still mapped ($devs); crypt-attached-umount first" || return
  local answer
  read -r -p "Remove the attached container from $file (truncate to $moff bytes)? [y/N] " answer
  [[ $answer == [yY] ]] || return 1
  if is_mac; then
    perl -e 'truncate($ARGV[0], $ARGV[1])' "$file" "$moff" \
      || error "crypt-attached-drop: truncate failed" || return
  else
    truncate -s "$moff" "$file" || error "crypt-attached-drop: truncate failed" || return
  fi
  echo "Removed attached container from $file"
}
