#!/usr/bin/env bash
# One-time setup of an Ubuntu 22.04 (or newer) machine for the load tests (ticket 18, docs/load-testing.md).
#   git clone git@github.com:Kou-shik2004/url-shortner.git && cd url-shortner && bash scripts/setup-ubuntu.sh
# What it does, in order (it asks for your sudo password once):
#   1. installs ca-certificates, curl, git, python3, bc (the load scripts use curl, python3 and bc)
#   2. installs Docker Engine and the Compose plugin from Docker's own apt repository, unless a Docker with
#      Compose 2.24 or newer is already there. Ubuntu's own `docker.io` package is too old:
#      docker-compose.load.yml uses the `!reset` and `!override` tags, which need Compose 2.24+.
#      Old packages that Docker's guide says to remove first (docker.io, podman-docker, ...) are removed.
#   3. adds you to the `docker` group (so `docker` works without sudo after you log in again)
#   4. pulls the k6 image the load tests run in (k6 itself is not installed on the machine)
#   5. asks the power-profiles service for "performance" if it exists
#   6. copies .env.example to .env when there is no .env (docker compose reads it; the example's values work as they are)
#   7. installs the Claude Code setup (docs/claude-setup/install-claude-setup.sh)
# It does not install Claude Code itself: do that first (https://docs.claude.com/en/docs/claude-code).
set -eu
[ "$(id -u)" -ne 0 ] || { echo "run it as your normal user, not root; it uses sudo where it needs to"; exit 1; }
cd "$(dirname "$0")/.."
. /etc/os-release
[ "$ID" = ubuntu ] || { echo "this script is for Ubuntu, this is $ID"; exit 1; }

sudo apt-get update
sudo apt-get install -y ca-certificates curl git python3 bc

docker_ok() {
  command -v docker >/dev/null || return 1
  local have
  have="$(docker compose version --short 2>/dev/null)" || return 1
  [ "$(printf '%s\n' 2.24.0 "${have#v}" | sort -V | head -1)" = 2.24.0 ]
}

if docker_ok; then
  echo "Docker with a recent Compose is already installed: $(docker --version)"
else
  for package in docker.io docker-doc docker-compose docker-compose-v2 podman-docker containerd runc; do
    if dpkg -s "$package" >/dev/null 2>&1; then sudo apt-get remove -y "$package"; fi
  done
  # Docker's official steps for Ubuntu (docs.docker.com/engine/install/ubuntu).
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi

sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
# `sudo` here because the group change is not active in this shell yet.
sudo docker pull grafana/k6

if command -v powerprofilesctl >/dev/null; then
  powerprofilesctl set performance
  echo "power profile: $(powerprofilesctl get)"
else
  echo "no powerprofilesctl: set the laptop to its performance mode by hand (plugged in) before a run"
fi

[ -f .env ] || cp .env.example .env

bash docs/claude-setup/install-claude-setup.sh

echo
echo "Machine for the results (write this in docs/load-testing.md, section Results):"
lscpu | grep -E "Model name|^CPU\(s\)"
free -g | sed -n 2p
echo
echo "Log out and in again (or run: newgrp docker) so docker works without sudo. Then start Claude Code in this"
echo "folder and say: Continue the load testing."
