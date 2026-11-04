#!/usr/bin/env bash

ROOT=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )/../.." &> /dev/null && pwd )
source $ROOT/scripts/shared.sh

# macOS has a Homebrew formula. On Linux the official universal installer
# downloads and unpacks a release archive, so curl and unzip must already
# be present. Supported on recent Ubuntu, Fedora and Amazon Linux 2023
# (x86_64 and aarch64). See https://cli.kiro.dev/install.
install_kiro_cli_linux() {
  curl -fsSL https://cli.kiro.dev/install | bash
}

install_mac() {
  brew install kiro-cli
}

install_ubuntu() {
  sudo apt install -y curl unzip
  install_kiro_cli_linux
}

install_centos() {
  sudo yum install -y curl unzip
  install_kiro_cli_linux
}

install() {
  local this=$(get_source)

  log "Installing kiro-cli"
  if is_mac; then
    install_mac
  fi

  if is_ubuntu; then
    install_ubuntu
  fi

  if is_centos; then
    install_centos
  fi

  log "Installing uv (Python package manager)"
  curl -LsSf https://astral.sh/uv/install.sh | sh

  log "Wiping ~/.kiro"
  rm -rf ~/.kiro

  log "Creating ~/.kiro"
  mkdir -p ~/.kiro

  log "Linking skills (namespace: home)"
  kiro_link_namespace ~/.kiro/skills home "$this/skills"

  log "Linking steering (namespace: home)"
  kiro_link_namespace ~/.kiro/steering home "$this/steering"

  log "Linking agents (per-file symlinks)"
  kiro_link_files_flat ~/.kiro/agents "$this/agents"

  log "Linking settings (per-file symlinks)"
  kiro_link_files_flat ~/.kiro/settings "$this/settings"

  bash_init_config
  bash_section "Kiro configuration"
  bash_export_source "$this/bashrc.aliases.sh"
}

if ! is_sourced; then
  install
fi
