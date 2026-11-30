#!/usr/bin/env bash

ROOT=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )/../.." \
  &> /dev/null && pwd )
source $ROOT/scripts/shared.sh

install_mac() {
  # FUSE-T build of VeraCrypt: no kernel extension, no security approval.
  # It pulls in the fuse-t cask as a dependency.
  brew install --cask veracrypt-fuse-t
}

install_ubuntu() {
  # Not in the default repos; VeraCrypt ships .deb packages on its site.
  log "Skipping veracrypt: install from https://www.veracrypt.fr"
}

install_centos() {
  log "Skipping veracrypt: install from https://www.veracrypt.fr"
}

install() {
  local this=$(get_source)

  if is_mac; then
    install_mac
  fi

  if is_ubuntu; then
    install_ubuntu
  fi

  if is_centos; then
    install_centos
  fi

  bash_init_config
  bash_section "VeraCrypt configuration"
  bash_export_source "$this/bashrc.functions.sh"
}

if ! is_sourced; then
  install
fi
