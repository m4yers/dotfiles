#!/usr/bin/env bash

# VeraCrypt file containers. Passwords are always prompted, never passed
# as arguments, so they stay out of shell history and `ps`.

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

# crypt-create <path> <size>   e.g. crypt-create /Volumes/USB/vault.hc 4G
crypt-create() {
  [[ $# -eq 2 ]] || error "Usage: crypt-create <path> <size, e.g. 500M or 4G>" || return
  [[ ! -e $1 ]] || error "crypt-create: $1 already exists" || return
  _crypt_bin --create "$1" \
    --size="$2" \
    --volume-type=normal \
    --encryption=AES \
    --hash=SHA-512 \
    --filesystem=exFAT \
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

# crypt-mount <path>   mounts vault.hc at /Volumes/vault
crypt-mount() {
  [[ $# -eq 1 ]] || error "Usage: crypt-mount <path>" || return
  [[ -f $1 ]] || error "crypt-mount: $1 not found" || return
  local base=$(basename -- "$1")
  local name=${base%.*}
  local mount_point="$(_crypt_mount_root)/$name"
  _crypt_bin --mount "$1" "$mount_point" \
    --pim=0 \
    --keyfiles="" \
    --protect-hidden=no \
  && echo "Mounted $1 at $mount_point"
}

# crypt-umount <path>   accepts the container file or its mount point
crypt-umount() {
  [[ $# -eq 1 ]] || error "Usage: crypt-umount <path>" || return
  _crypt_bin --dismount "$1"
}

crypt-umount-all() {
  _crypt_bin --dismount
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
# crypt-attach appends, in place, to a carrier file:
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

# crypt-attach <carrier> <size>   append a marker + new exFAT container to
# <carrier> in place. Prompts for a marker passphrase, then the volume
# password. e.g. crypt-attach holiday.mp4 256M
crypt-attach() {
  [[ $# -eq 2 ]] || error "Usage: crypt-attach <carrier> <size, e.g. 256M or 4G>" || return
  [[ -f $1 ]] || error "crypt-attach: $1 is not a regular file" || return
  local carrier=$1 size=$2 marker
  marker=$(_crypt_read_marker) || error "crypt-attach: empty marker passphrase" || return
  ! _crypt_marker_offset "$carrier" "$marker" >/dev/null \
    || error "crypt-attach: $carrier already has a container for this passphrase" || return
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

_crypt_mount_attached_mac() {
  local file=$1 coff=$2 csize=$3 mount_point=$4
  local dev
  dev=$(hdiutil attach -nomount -imagekey diskimage-class=CRawDiskImage \
    -section "$(( coff / 512 )),$(( csize / 512 ))" "$file" | awk 'NR==1{print $1}') \
    || error "crypt-mount-attached: hdiutil could not map $file" || return
  _crypt_bin --mount "$dev" "$mount_point" --pim=0 --keyfiles="" --protect-hidden=no \
    && echo "Mounted attached container from $file at $mount_point (device $dev)"
}

_crypt_mount_attached_linux() {
  local file=$1 coff=$2 csize=$3 mount_point=$4
  local dev
  dev=$(sudo losetup --find --show --offset "$coff" --sizelimit "$csize" "$file") \
    || error "crypt-mount-attached: losetup could not map $file" || return
  _crypt_bin --mount "$dev" "$mount_point" --pim=0 --keyfiles="" --protect-hidden=no \
    && echo "Mounted attached container from $file at $mount_point (device $dev)"
}

# crypt-mount-attached <file>   prompt for the marker passphrase, find its
# marker in <file>, and mount the container that follows it.
crypt-mount-attached() {
  [[ $# -eq 1 ]] || error "Usage: crypt-mount-attached <file>" || return
  [[ -f $1 ]] || error "crypt-mount-attached: $1 not found" || return
  local file=$1 marker moff
  marker=$(_crypt_read_marker) || error "crypt-mount-attached: empty marker passphrase" || return
  moff=$(_crypt_marker_offset "$file" "$marker") \
    || error "crypt-mount-attached: no container for this passphrase in $file" || return
  local hdr csize
  hdr=$(dd if="$file" bs=1 skip="$moff" count=512 2>/dev/null | tr -d '\0')
  csize=$(echo "$hdr" | awk 'NR==1{print $2}')
  [[ $csize =~ ^[0-9]+$ ]] || error "crypt-mount-attached: bad attach header in $file" || return
  local coff=$(( moff + 512 ))
  local name; name=$(basename -- "$file"); name="${name%.*}-attached"
  local mount_point="$(_crypt_mount_root)/$name"
  if is_mac; then
    _crypt_mount_attached_mac "$file" "$coff" "$csize" "$mount_point"
  else
    _crypt_mount_attached_linux "$file" "$coff" "$csize" "$mount_point"
  fi
}
