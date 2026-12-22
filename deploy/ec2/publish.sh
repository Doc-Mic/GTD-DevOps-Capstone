#!/usr/bin/env bash
# Run as root in /opt/gtd on a dedicated instance with an active expiry timer.
set -euo pipefail
cd /opt/gtd
# Refuse stale, failed, incomplete or locally modified releases before any changes.
/usr/bin/python3 -IB deploy/ec2/verify_gate.py "${2:?Missing commit ID from git archive}"
export PATH="/opt/gtd-tools/bin:$PATH"
test -f /var/lib/gtd-ready
systemctl is-active --quiet gtd-expiry.timer
IP="$(python3 -c 'import ipaddress,sys; a=ipaddress.IPv4Address(sys.argv[1]); assert a.is_global;print(a)' "$1")"
test -s /opt/gtd-data/events.csv
chown 65534:65534 /opt/gtd-data/events.csv
chmod 400 /opt/gtd-data/events.csv
umask 077
cat >.env <<EOF
PUBLIC_IP=$IP
GTD_DATA_FILE=/opt/gtd-data/events.csv
DATASET_LABEL="START Global Terrorism Database · July 2018 release"
FOREST_JOBS=1
EOF
export COMPOSE_FILE=compose.yaml:compose.ec2.yaml
export COMPOSE_PARALLEL_LIMIT=1
docker compose config --quiet
# Build sequentially to bound memory during Angular compilation.
for service in ml-service backend-php frontend; do docker compose build "$service"; done
docker compose up -d --no-build --wait --wait-timeout 780
docker compose ps
python3 tests/verify_release.py
mkdir -p /var/log/gtd
for n in 1 2; do
    ANSIBLE_NOCOLOR=1 ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml | tee "/var/log/gtd/ansible-$n.txt"
done
test "$(grep -Ec 'changed=0 .*unreachable=0 .*failed=0' /var/log/gtd/ansible-2.txt)" -eq 3
# Only the public certificate challenge is reachable before verification.
cat >/etc/nginx/sites-available/default <<'EOF'
server {
    listen 80 default_server;
    location ^~ /.well-known/acme-challenge/ { root /var/www/html; }
    location / { return 503; }
}
EOF
nginx -t && systemctl reload nginx
certbot certonly --non-interactive --agree-tos --register-unsafely-without-email \
    --cert-name gtd-demo --preferred-profile shortlived --ip-address "$IP" \
    --webroot -w /var/www/html --keep-until-expiring
sed "s/__IP__/$IP/g" deploy/ec2/nginx.conf >/etc/nginx/sites-available/default
nginx -t
systemctl reload nginx
cat >/etc/systemd/system/gtd-renew.service <<'EOF'
[Unit]
Description=Renew the public IP certificate and reload nginx
[Service]
Type=oneshot
ExecStart=/opt/gtd-tools/bin/certbot renew --quiet --deploy-hook "/usr/bin/systemctl reload nginx"
EOF
cat >/etc/systemd/system/gtd-renew.timer <<'EOF'
[Unit]
Description=Check the short-lived certificate every twelve hours
[Timer]
OnCalendar=*-*-* 00,12:00:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now gtd-renew.timer
systemctl list-timers gtd-expiry.timer gtd-renew.timer --no-pager
curl --fail --silent --show-error --resolve "$IP:443:127.0.0.1" "https://$IP/api/health"
