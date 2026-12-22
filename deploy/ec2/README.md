# Temporary Stockholm deployment

This is a disposable teaching environment for the historical study. Use a new Ubuntu 24.04 instance. The provisioning steps set an absolute expiry time and terminate the instance on operating system shutdown. **Do not run the bootstrap on an existing machine or store permanent data here.** All demo accounts and comparisons disappear with the root volume. Keep source files and research data separately.

## Before launch

1. Use a clean archive of the current main branch. The first step in publish.sh checks the public GitHub API for the latest main push on that exact commit. A missing archive commit ID or a mismatch with the main branch stops deployment, even if a cached response shows a previous green run. It requires successful integration and deployment-gate jobs, then compares every deployed source file against the Git tree. The check blocks offline, pending, failed, skipped, stale and locally modified releases before any build or provisioning changes by the publisher. No token is needed. To check without changing the running services, run **sudo /usr/bin/python3 -IB /opt/gtd/deploy/ec2/verify_gate.py "$REVISION"** from the host with the full commit ID from the archive. Use a fresh extraction directory for each release to avoid stale files. The December release used [this integration run](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/50990204835). AWS credentials are not stored in GitHub.
2. Verify the selected AWS plan, available credits and expiry in Billing. For a credits-only demonstration, proceed only with an active Free account plan, sufficient credits and a deadline before the plan ends. Check the [AWS plan rules](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html). A budget alert alone does not cap charges.
3. Generate an ED25519 key with OpenSSH. Protect the private key locally and import only the public half into EC2. In eu-north-1 choose a default public subnet and an Ubuntu Server 24.04 LTS x86-64 image from Canonical. Resolve it through the public SSM parameter /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id.
4. Use one eligible t3.small with standard CPU credits, an encrypted 20 GiB gp3 root disk set to delete on termination, an automatically assigned public IPv4, IMDSv2 required and hop limit 1. The security group permits TCP 22 from the administrator’s current IPv4 /32 only and TCP 80 and 443 from 0.0.0.0/0. Do not expose 8080, 5000, SQLite or the Docker socket. No inbound IPv6 rules are needed.
5. Replace the literal __EXPIRES_UTC__ in [first-boot.sh](first-boot.sh) with an absolute future UTC time, e.g. YYYY-MM-DD HH:MM:SS UTC with the actual digits filled in, and pass the rendered script as EC2 user data. Set **instance-initiated shutdown behavior to Terminate**. The systemd timer runs on the instance and needs it to remain powered on. A manual EC2 Stop can leave storage allocated. If ending early, terminate the demo instance and confirm the volume was deleted.

## Prepare the server

Verify the SSH host key against EC2 system output before accepting it. Connect as ubuntu. Wait for cloud-init to finish, then check the timer and the package installation.

~~~sh
cloud-init status --wait
sudo test -f /var/lib/gtd-ready
sudo systemctl list-timers gtd-expiry.timer
sudo docker compose version
sudo docker buildx version
~~~

Use an authorized GTD copy. The reduced CSV is still licensed. Transfer it directly to the user's own host over SSH and never publish the input file or commit it. From a trusted workstation with Python 3.11 or later, use a private working directory outside the checkout and a previously verified host key.

~~~sh
umask 077
# Set PRIVATE, GTD_CSV, KEY and IP to the private directory, dataset path, local key and public address.
python deploy/ec2/prepare_data.py "$GTD_CSV" "$PRIVATE/events.csv.gz"
git fetch origin main
git archive origin/main --format=tar.gz --output="$PRIVATE/app.tar.gz" backend-php frontend ml-service ansible tests deploy compose.yaml compose.ec2.yaml
scp -i "$KEY" "$PRIVATE/app.tar.gz" "$PRIVATE/events.csv.gz" "ubuntu@$IP:"
ssh -i "$KEY" "ubuntu@$IP"
~~~

On the new server, extract only the reviewed archive, with the CSV outside both the application and web roots. Set IP to the assigned public IPv4. Read [publish.sh](publish.sh) before running it. It requests a short-lived public IP certificate from Let’s Encrypt, accepts the subscriber terms and installs a renewal timer.

~~~sh
set -eu
REVISION=$(python3 -c 'import tarfile; print(tarfile.open("app.tar.gz").pax_headers["comment"])')
test -n "$REVISION"
chmod 600 events.csv.gz
sudo tar -xzf app.tar.gz -C /opt/gtd
sudo sh -c 'umask 077; gzip -dc /home/ubuntu/events.csv.gz > /opt/gtd-data/events.csv'
rm -f events.csv.gz app.tar.gz
sudo bash /opt/gtd/deploy/ec2/publish.sh "$IP" "$REVISION"
~~~

The application binds only to loopback on port 8080. Host Nginx terminates TLS and limits API requests. PHP uses secure cookies and one allowed origin. The internal Gunicorn worker runs under UID 65534 and fits the forest once per worker startup. The deployment checks the expected archive aggregates and classification counts, runs Ansible twice and checks the second recap for all three services. The certificate renewal timer checks twice a day, since the IP certificate lifetime is shorter than seven days.

## Verify and retire

From a different machine run the following while the demo is active.

~~~sh
curl -fsS "https://$IP/api/health"
BASE_URL="https://$IP" python tests/verify_release.py
~~~

Check the browser’s certificate, the reported-death comparison, the model evaluation and a saved analysis. On the server check both timers, /var/log/gtd/ansible-2.txt and the service status with the two Compose files. After the deadline check the EC2 instance state and volume list, and remove the unused demo security group and imported key pair. Never reuse an old demo address after termination, since AWS can assign it to another customer.
