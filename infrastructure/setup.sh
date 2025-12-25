#!/bin/bash
set -e

# 1. Update System
echo "Updating apt packages..."
sudo apt-get update
sudo apt-get upgrade -y

# 2. Install Docker & Docker Compose
echo "Installing Docker..."
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=\"$(dpkg --print-architecture)\" signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  \"$(. /etc/os-release && echo "$VERSION_CODENAME")\" stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 3. Add User to Docker Group
echo "Adding user to docker group..."
sudo usermod -aG docker $USER

# 4. Install Git
echo "Installing Git..."
sudo apt-get install -y git

# 5. Setup Directories
echo "Setting up directories..."
mkdir -p ~/projects
mkdir -p ~/postgres_data

# 6. Enable Swap (6GB)
# Check if swapfile exists
if [ ! -f /swapfile ]; then
    echo "Creating 6GB Swap File..."
    sudo fallocate -l 6G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
else
    echo "Swap file already exists."
fi

echo "✅ Server Setup Complete! Please logout and login again for Docker group changes to take effect."
