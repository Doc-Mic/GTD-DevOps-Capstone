# Global Terrorism Dynamics

Explore historical incident counts by region and year, compare casualty reporting rules, and save the results of a selection to a private account. This is a local research application for the Semester VII DevOps capstone.

[Research manuscript](paper/IEEE_GTD_Paper.pdf) · [LaTeX source](paper/IEEE_GTD_Paper.tex) · [Data contract](dataset/README.md) · [CI runs](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions)

## Research question

How many reported fatalities disappear if an analyst requires both a death count and an injury count for every incident? The reference calculation sums every known death count. The paired calculation sums deaths only when the injury field is also available. The difference consists entirely of recorded values. No missing outcome is estimated.

In the July 2018 GTD release, 181,691 incidents include 411,868 reported deaths. The paired population has 164,817 records and 351,274 deaths. Requiring both fields excludes **60,594 reported deaths (14.71%)**. There are no event-level observations for 1993. The chart preserves the coverage gap. These are historical aggregates, not estimates of current risk.

![Dashboard showing the comparison for the historical release](docs/evidence/historical-dashboard.png)

## Run locally

Install Docker with Compose. From the repository root run:

~~~sh
docker compose up -d --build --wait
docker compose ps
~~~

Open [localhost:8080](http://localhost:8080). A clean checkout uses the eight fictional records in [dataset/sample.csv](dataset/sample.csv). To try the saved results workflow, select Alpha Region and 2000–2002. Choose **Apply filters**, then **Saved analyses** and **Register**. Use a test email and a unique test password. Save the comparison and sign back in to view its details. Three of four reported deaths are excluded in this synthetic selection.

For the historical release, copy .env.example to .env, point GTD_DATA_FILE at an authorized local file outside the repository and change DATASET_LABEL to the release name. Run the same Compose command again. Never commit the licensed file, extracts, secrets, credentials or model binaries. [START terms](https://www.start.umd.edu/gtd-download) apply. Use only the fictional sample in CI. The synthetic sample is a test fixture, not a subset of the original records.

Stop with docker compose down. The accounts volume persists between restarts. Only the frontend binds a host port, on loopback by default. Changing that port also requires updating APP_ORIGINS.

## Architecture

~~~mermaid
flowchart LR
  Browser -->|HTTP 8080| UI[Angular and Nginx]
  UI -->|/api| PHP[PHP 8.3 and Apache]
  PHP -->|user sessions and results| DB[(SQLite volume)]
  PHP -->|internal HTTP| Python[Flask research service]
  CSV[Read-only CSV] --> Python
~~~

The PHP API validates filters, restricts origins, handles registration, authentication and saved results, and computes the difference between the two reporting rules. The Flask service groups the source records by year and region. The browser receives aggregate data. Saved results are recalculated server-side and restricted to their owner. The API returns the last 50 entries for the signed-in account.

| Route | Purpose |
| --- | --- |
| GET /api/health, /api/metadata | PHP health and dataset coverage |
| GET /api/dashboard | Full dashboard, or provide startYear, endYear and optional region |
| POST /api/register, /api/login, /api/logout | Create and manage a session |
| GET /api/session | Current account |
| POST /api/results | Save an analysis from year and region inputs |
| GET /api/results, /api/results/{id} | Browse and open personal results |

## Verification

Use Python 3.11 or newer. The first two tests require the **synthetic** stack and create disposable accounts in its database. Run them against a test environment.

~~~sh
python tests/integration.py
python -m pip install playwright==1.58.0
python -m playwright install chromium
python tests/browser_flow.py
~~~

For a **licensed historical** stack, run python tests/verify_release.py instead. This read-only check covers annual gaps, missingness, the South Asia filter, and the 2014 and full-release comparisons.

- [Historical verification output](docs/evidence/full-release.txt)
- [Local container health](docs/evidence/compose.txt)
- [Browser test with synthetic records](docs/evidence/comparison.png)

### Independent and combined workflows

- [PHP CI](.github/workflows/backend-ci.yml) runs for backend-php changes. Composer validation, syntax checks, PHPStan, PHPUnit and a source archive.
- [Angular CI](.github/workflows/frontend-ci.yml) runs for frontend changes. Clean dependency install, TypeScript checks, unit tests and a production build.
- [Full stack E2E](.github/workflows/integration-e2e.yml) starts all services, exercises Python tests, checks session and account isolation, and runs a Chromium user journey. The release eligibility job requires successful integration. It does not deploy to AWS.

Development branches start from develop. Review changes on feature branches before promotion to main.

### Ansible

On a Linux control node with Docker access, Ansible and the community.docker collection, target the running default Compose project. The playbook uses raw commands for the minimal images and checks curl on all three containers.

~~~sh
ansible-galaxy collection install community.docker
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml
~~~

The second recap should show changed=0, unreachable=0 and failed=0 for each container. A container recreation discards runtime package installations, so reapply after rebuilding.

## Research and deployment status

The paper is the 16-page IEEE conference draft from the earlier two-service dashboard. Its implementation section describes that earlier version. The current three-service architecture and verification are documented above.

The earlier semester project cites [Abdalsalam et al. (2024)](https://doi.org/10.7717/peerj-cs.2252) and adapts a Random Forest comparator. That experiment has a different research objective from the descriptive comparison here. Confirm the approved semester contribution before combining experiments or making novelty claims.

Remaining work includes the approved research integration, cloud deployment and evidence, the target journal template and a dedicated reproducibility section. Use a production WSGI server, TLS, secure cookies, appropriate access controls and a restricted security group before any public release. No EC2 endpoint is configured.
## Verified development runs

- [PHP backend](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/50982164810) and [Angular frontend](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/50982165026) at 9f31dac.
- [Full stack browser test and Ansible checks](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/50982518660) at 6967153. The hosted runner used the fictional sample. [Two playbook recaps](docs/evidence/ansible.txt) show that all three containers passed the second run without changes.

The first hosted browser setup failed on Ubuntu 26.04. The successful workflow uses Ubuntu 24.04 with Python 3.12 and Playwright 1.58.0.
