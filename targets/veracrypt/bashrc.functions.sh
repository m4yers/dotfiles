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
  if [[ "$(uname -s)" == "Darwin" ]]; then
    echo /Volumes
  else
    echo /media/$USER
  fi
}

# crypt-create <path> <size>   e.g. crypt-create /Volumes/USB/vault.hc 4G
crypt-create() {
  if [[ $# -ne 2 ]]; then
    echo "Usage: crypt-create <path> <size, e.g. 500M or 4G>" >&2
    return 1
  fi
  if [[ -e $1 ]]; then
    echo "crypt-create: $1 already exists" >&2
    return 1
  fi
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

# crypt-mount <path>   mounts vault.hc at /Volumes/vault
crypt-mount() {
  if [[ $# -ne 1 ]]; then
    echo "Usage: crypt-mount <path>" >&2
    return 1
  fi
  if [[ ! -f $1 ]]; then
    echo "crypt-mount: $1 not found" >&2
    return 1
  fi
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
  if [[ $# -ne 1 ]]; then
    echo "Usage: crypt-umount <path>" >&2
    return 1
  fi
  _crypt_bin --dismount "$1"
}

crypt-umount-all() {
  _crypt_bin --dismount
}

crypt-umount-list() {
  _crypt_bin --list
}
