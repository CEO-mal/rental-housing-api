#!/bin/sh
# One-time setup of a fresh Ubuntu 24.04 EC2 instance: swap, Docker, Docker Compose, git.
# Usage on the server:  sh deploy/ec2-setup.sh   (safe to run again)
set -e

echo "==> Adding 2 GB swap (MySQL + Docker build need more than 1 GB RAM)"
if ! swapon --show | grep -q /swapfile; then
    sudo fallocate -l 2G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi

echo "==> Installing Docker, Docker Compose and git"
sudo apt-get update -y
sudo apt-get install -y docker.io docker-compose-v2 git

echo "==> Starting Docker on boot"
sudo systemctl enable --now docker

echo "==> Allowing user '$USER' to run docker without sudo"
sudo usermod -aG docker "$USER"

docker --version
docker compose version
echo "==> Done. Log out and log in again (exit + ssh), so the docker group takes effect."
