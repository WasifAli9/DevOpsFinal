#!/bin/bash
set -e

echo "Adding swap so Minikube can run on a small server..."
if [ ! -f /swapfile ]; then
  sudo fallocate -l 6G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi

echo "Installing tools..."
sudo apt-get update
sudo apt-get install -y curl wget apt-transport-https ca-certificates gnupg python3-pip python3-venv unzip conntrack

if ! command -v kubectl >/dev/null 2>&1; then
  curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
  sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
  rm kubectl
fi

if ! command -v minikube >/dev/null 2>&1; then
  curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
  sudo install minikube-linux-amd64 /usr/local/bin/minikube
  rm minikube-linux-amd64
fi

if ! command -v google-chrome >/dev/null 2>&1 && ! command -v chromium-browser >/dev/null 2>&1 && ! command -v chromium >/dev/null 2>&1; then
  sudo apt-get install -y chromium-browser || sudo apt-get install -y chromium || true
fi

sudo usermod -aG docker ubuntu
sudo usermod -aG docker jenkins

sudo mkdir -p /mnt/data/campusmart-postgres
sudo chmod 777 /mnt/data/campusmart-postgres

echo "Setup finished."
minikube version || true
kubectl version --client || true
docker --version
free -h
