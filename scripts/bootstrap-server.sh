#!/usr/bin/env bash
# Run manually as root on the agreed dedicated Ubuntu 24.04 host.
set -euo pipefail
umask 077
[[ $EUID -eq 0 ]] || { echo "Run as root"; exit 1; }
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || { echo "Expected Ubuntu 24.04"; exit 1; }
[[ $# -eq 2 ]] || { echo "Usage: bash scripts/bootstrap-server.sh PUBLIC_IP DEPLOY_PUBLIC_KEY_FILE"; exit 1; }
site=$1
key_file=$2
python3 -c 'import ipaddress,sys; assert ipaddress.ip_address(sys.argv[1]).version == 4 and ipaddress.ip_address(sys.argv[1]).is_global' "$site"
ssh-keygen -l -f "$key_file" >/dev/null
[[ $(wc -l < "$key_file") -eq 1 ]] || { echo "Supply one public key"; exit 1; }
apt-get update
apt-get install -y ca-certificates curl git openssl ufw
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
printf 'deb [arch=%s signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu %s stable\n' "$(dpkg --print-architecture)" "$VERSION_CODENAME" > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
id redai-deploy >/dev/null 2>&1 || useradd -m -s /bin/bash redai-deploy
passwd -l redai-deploy
# Do not add deploy user to docker group: Docker access is root-equivalent.
install -d -m 0700 /opt/redai /opt/redai/releases /etc/redai
install -m 0755 scripts/deploy-demo.sh /usr/local/sbin/redai-deploy
install -m 0755 scripts/ssh-deploy-wrapper.sh /usr/local/sbin/redai-ssh-deploy
printf 'redai-deploy ALL=(root) NOPASSWD: /usr/local/sbin/redai-deploy\n' > /etc/sudoers.d/redai-deploy
chmod 0440 /etc/sudoers.d/redai-deploy
visudo -cf /etc/sudoers.d/redai-deploy
install -d -m 0700 -o redai-deploy -g redai-deploy /home/redai-deploy/.ssh
printf 'restrict,command="/usr/local/sbin/redai-ssh-deploy" %s\n' "$(cat "$key_file")" > /home/redai-deploy/.ssh/authorized_keys
chown redai-deploy:redai-deploy /home/redai-deploy/.ssh/authorized_keys
chmod 0600 /home/redai-deploy/.ssh/authorized_keys
if [[ ! -e /etc/redai/demo.env ]]; then
    read -r -s -p "Set a unique demo browser password (at least 16 characters): " password
    echo
    [[ ${#password} -ge 16 ]] || { echo "Password too short"; exit 1; }
    hash=$(printf '%s\n' "$password" | docker run --rm -i caddy:2.11.9-alpine caddy hash-password)
    unset password
    [[ $hash == '$2a$'* || $hash == '$2b$'* ]] || { echo "Unexpected bcrypt output"; exit 1; }
    {
      printf 'DEMO_SITE=%s\n' "$site"
      printf 'DEMO_AUTH_HASH=\x27%s\x27\n' "$hash"
      printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)"
      printf 'S3_ACCESS_KEY_ID=%s\n' "$(openssl rand -hex 16)"
      printf 'S3_SECRET_ACCESS_KEY=%s\n' "$(openssl rand -hex 32)"
    } > /etc/redai/demo.env
fi
# Assume SSH port 22, as agreed. Keep existing SSH session and rules.
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw default deny incoming
ufw default allow outgoing
ufw --force enable
printf '\nBootstrap completed. Verify SSH key access before changing root SSH policy.\n'
printf 'Verify the following host key via your provider console before adding it to GitHub:\n'
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
printf '%s %s\n' "$site" "$(cat /etc/ssh/ssh_host_ed25519_key.pub | cut -d ' ' -f1,2)"
