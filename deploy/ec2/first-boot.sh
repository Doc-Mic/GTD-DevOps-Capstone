#!/usr/bin/env bash
# EC2 user data, Ubuntu 24.04. Use only on a new, disposable demo instance.
set -euo pipefail
# The launcher replaces this UTC deadline before calling RunInstances.
deadline='__EXPIRES_UTC__'
test "$(date -ud "$deadline" +%s)" -gt "$(date -u +%s)"
cat >/etc/systemd/system/gtd-expiry.service <<'EOF'
[Unit]
Description=End the temporary GTD research demo
[Service]
Type=oneshot
ExecStart=/usr/bin/systemctl poweroff
EOF
cat >/etc/systemd/system/gtd-expiry.timer <<EOF
[Unit]
Description=Power off this demo at the agreed UTC deadline
[Timer]
OnCalendar=$deadline
Persistent=true
AccuracySec=1s
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now gtd-expiry.timer
systemctl is-active gtd-expiry.timer
echo "GTD-HOST-KEY $(cat /etc/ssh/ssh_host_ed25519_key.pub)" > /dev/console
if [ ! -f /gtd.swap ]; then
    fallocate -l 2G /gtd.swap
    chmod 600 /gtd.swap
    mkswap /gtd.swap
    swapon /gtd.swap
    echo '/gtd.swap none swap sw 0 0' >>/etc/fstab
fi
export DEBIAN_FRONTEND=noninteractive
apt-get -o Acquire::Retries=4 update
apt-get -o Acquire::Retries=4 install -y --no-install-recommends docker.io docker-compose-v2 docker-buildx nginx python3-venv ca-certificates curl
systemctl enable --now docker
python3 -m venv /opt/gtd-tools
/opt/gtd-tools/bin/pip install 'ansible-core>=2.18,<2.21' 'certbot>=5.4,<7'
/opt/gtd-tools/bin/ansible-galaxy collection install community.docker
install -d -m 700 /opt/gtd /opt/gtd-data
touch /var/lib/gtd-ready
