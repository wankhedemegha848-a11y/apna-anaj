#!/bin/bash
# Runs once when the EC2 server first boots.
set -euxo pipefail

dnf install -y docker git
systemctl enable --now docker

# Docker Compose plugin
mkdir -p /usr/local/lib/docker/cli-plugins
curl -SL "https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

# Get the code
git clone "${repo_url}" /opt/apna-anaj
chown -R ec2-user:ec2-user /opt/apna-anaj
cd /opt/apna-anaj

cat > .env <<ENV
POSTGRES_USER=apna
POSTGRES_PASSWORD=${db_password}
POSTGRES_DB=apnaanaj
ENV

docker compose up -d --build
