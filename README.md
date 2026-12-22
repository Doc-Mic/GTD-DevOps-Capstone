# Global Terrorism Dynamics: A Data-Driven Analysis of 181,691 Incidents

[Project report](docs/Capstone_Project_Report.pdf) · [Research paper](paper/IEEE_GTD_Paper.pdf) · [Journal manuscript](paper/Journal_Manuscript.pdf) · [Actions](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions)

Explore a historical period, compare casualty reporting rules, evaluate a Random Forest on held-out records and save the results to a private account.

## 1. Research contribution and dataset

The approved project combines the semester Random Forest with a reporting-gap analysis. It asks whether requiring complete casualty data changes the historical picture and the model evaluation to the same extent.

The baseline is M. Abdalsalam, C. Li, A. Dahou and N. Kryvinska, [“Terrorism group prediction using feature combination and BiGRU with self-attention mechanism”](https://doi.org/10.7717/peerj-cs.2252), *PeerJ Computer Science*, 10, e2252, 2024. Their 36-label task differs from this 32-label experiment. We evaluate a structured Random Forest against a majority classifier on the same test rows. Our contribution is the comparison of two reporting rules using a fixed classifier and unchanged test split.

### Historical reporting

How many reported fatalities disappear if an analyst requires both a death count and an injury count for every incident? The reference calculation sums every known death count. The paired calculation sums deaths only when the injury field is also available. The difference consists entirely of recorded values. No missing outcome is estimated.

In the July 2018 GTD release, 181,691 incidents include 411,868 reported deaths. The paired population has 164,817 records and 351,274 deaths. Requiring both fields excludes **60,594 reported deaths (14.71%)**. There are no event-level observations for 1993. The chart preserves the coverage gap. These are historical aggregates, not estimates of current risk.

### Retrospective classification

We retained 58,520 events with a known group recorded at least 500 times. We trained 200 trees with 19 structured features on 46,816 incidents and evaluated 11,704 held-out incidents. Casualty fields are excluded from the predictors. The stratified split and forest use seed 42.

| Scoring population | Correct | Total | Accuracy |
| --- | ---: | ---: | ---: |
| All held-out cases | 11,167 | 11,704 | 95.41% |
| Both outcomes present | 9,599 | 10,088 | 95.15% |
| At least one outcome missing | 1,568 | 1,616 | 97.03% |

Macro precision was 94.37%, macro recall 91.97%, macro F1 92.87% and majority accuracy 12.78%. Requiring both fields reduced accuracy by 0.26 percentage points while removing 14.71% of reported deaths from the wider archive. The test measures agreement with historical labels. Different temporal, geographic and class distributions may explain the gap. It cannot establish responsibility or forecast future events.

The licensed incident file is 162.8 MB. The [historical sample](dataset/historical_sample.csv) contains actual annual aggregates for 2012–2017, selected from the full historical series. Run **python dataset/verify_public.py** to check those rows, the reporting gap and the holdout scores offline. The eight fictional records used to exercise the app are separate. Refit the forest only on an authorized July 2018 release.

[Field dictionary and preprocessing](dataset/README.md) · [Annual aggregate data](dataset/annual.json) · [Holdout results](dataset/holdout.json)

![Historical model and coverage results served through PHP](docs/evidence/model.png)

## 2. Architecture

~~~mermaid
flowchart LR
  Browser -->|HTTP 8080| UI[Angular and Nginx]
  UI -->|/api| PHP[PHP 8.3 and Apache]
  PHP -->|user sessions and results| DB[(SQLite volume)]
  PHP -->|internal HTTP| Python[Flask research service]
  CSV[Read-only CSV] --> Python
  Python --> RF[19-feature Random Forest]
  Python --> Totals[Annual and regional aggregates]
~~~

The PHP API validates filters, restricts origins, handles registration, authentication and saved results, and computes the difference between the two reporting rules. The Flask service groups the source records by year and region. The browser receives aggregate data. Saved results are recalculated server-side and restricted to their owner. The API returns the last 50 entries for the signed-in account.

| Route | Purpose |
| --- | --- |
| GET /api/health, /api/metadata | PHP health and dataset coverage |
| GET /api/dashboard | Full dashboard, or provide startYear, endYear and optional region |
| POST /api/register, /api/login, /api/logout | Create and manage a session |
| GET /api/session | Current account |
| POST /api/evaluate | Submit startYear, endYear and region to score the selected historical holdout |
| POST /api/results | Recompute and save both analyses from year and region inputs |
| GET /api/results, /api/results/{id} | Browse and open personal results |

The browser submits the selected year range and region. The internal service retrieves the corresponding held-out feature vectors and calls the fitted classifier. No raw incident, group assignment or trained binary leaves the service. SQLite persists aggregate records in the accounts volume.

## 3. Local setup and Docker Compose

### Quick start

Install Docker with Compose. From the repository root run:

~~~sh
docker compose up -d --build --wait --wait-timeout 420
docker compose ps
~~~

The three images use version 1.1.0. The default Compose project is gtd-capstone. The first startup fits the forest, so allow several minutes on the full release. Open [localhost:8080](http://localhost:8080). A clean checkout uses the eight fictional records in [dataset/sample.csv](dataset/sample.csv). Choose **Evaluate selection** to score the two fictional holdout records. To try the saved results workflow, select Alpha Region and 2000–2002. Choose **Apply filters**, then **Saved analyses** and **Register**. Use a test email and a unique test password. Save the comparison and sign back in to view its details. Three of four reported deaths are excluded in this synthetic selection.

For the historical release, copy .env.example to .env, point GTD_DATA_FILE at an authorized local file outside the repository and change DATASET_LABEL to the release name. Run the same Compose command again. Never commit the licensed file, extracts, secrets, credentials or model binaries. [START terms](https://www.start.umd.edu/gtd-download) apply. Use only the fictional sample in CI. The synthetic sample is a test fixture, not a subset of the original records.

Stop with docker compose down. The accounts volume persists between restarts. Only the frontend binds a host port, on loopback by default. Changing that port also requires updating APP_ORIGINS.

### Local development without Docker

Use Python 3.12, PHP 8.3 with PDO SQLite, Composer 2 and Node 26. Run the following from the repository root in three separate POSIX terminals. In PowerShell, set the same environment variables using $env:NAME before launching each process.

~~~sh
# Terminal 1
python -m venv .venv
. .venv/bin/activate
python -m pip install -r ml-service/requirements.txt
GTD_CSV_PATH="$PWD/dataset/sample.csv" python ml-service/app.py
~~~

~~~sh
# Terminal 2
cd backend-php
composer install
RESEARCH_URL=http://127.0.0.1:5000 DB_FILE="$PWD/local.sqlite" \
  APP_ORIGINS=http://localhost:4200,http://127.0.0.1:4200 \
  php -S 127.0.0.1:8080 -t public public/index.php
~~~

~~~sh
# Terminal 3
cd frontend
npm ci
npm start
~~~

Open [localhost:4200](http://localhost:4200). Angular proxies /api to PHP on port 8080. Stop the Compose stack first to free that port. For Compose defaults, see [.env.example](.env.example). Keep SECURE_COOKIES=false for local HTTP and enable it with HTTPS. FOREST_JOBS bounds training concurrency.

### Verification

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

## 4. Independent and combined workflows

- [PHP CI](.github/workflows/backend-ci.yml) runs for backend-php changes. Composer validation, syntax checks, PHPStan, PHPUnit and a source archive.
- [Angular CI](.github/workflows/frontend-ci.yml) runs for frontend changes. Clean dependency install, TypeScript checks, unit tests and a production build.
- [Full stack E2E](.github/workflows/integration-e2e.yml) starts all services, exercises Python tests, checks session and account isolation, and runs a Chromium user journey. The release eligibility job requires successful integration. It does not deploy to AWS.

Development uses feature branches, develop and main. The two path filters isolate service-specific failures. The integration job tests all three tiers and its dependent deployment gate cannot run after a failed assertion. The EC2 [publisher](deploy/ec2/publish.sh) calls a [release verifier](deploy/ec2/verify_gate.py) before building or starting any containers. It requires the full commit ID from the Git archive to match main, checks the latest push run on that revision, requires both jobs to have passed and matches the source files to the GitHub tree. Missing results, API failure or changed files stop the manual release. The tests cover these rejection paths.

The three GitHub Actions screenshots below show [revision 174d230](https://github.com/Doc-Mic/GTD-DevOps-Capstone/commit/174d2308b9538a8995bbc6afa8504ec678552102). The service workflows were dispatched independently on the same revision for comparison. The push to main triggered the combined workflow. The screenshots link to the corresponding runs.

### [PHP backend CI · run 51000360734](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/51000360734)

[![PHP backend CI on GitHub Actions](docs/evidence/backend-ci.png)](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/51000360734)

[Job log summary](docs/evidence/backend-ci.txt)

### [Angular frontend CI · run 51000363852](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/51000363852)

[![Angular frontend CI on GitHub Actions](docs/evidence/frontend-ci.png)](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/51000363852)

[Job log summary](docs/evidence/frontend-ci.txt)

### [Full stack E2E · run 51000349091](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/51000349091)

[![Full stack E2E on GitHub Actions](docs/evidence/integration-e2e.png)](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/51000349091)

[Job log summary](docs/evidence/integration-e2e.txt)

[Live dashboard screenshot](docs/evidence/historical-dashboard.png) · [PHP health response](docs/evidence/php.png) · [Hosted browser test](docs/evidence/comparison.png)

## 5. Ansible and AWS EC2

On a Linux control node with Docker access, Ansible and the community.docker collection, target the running default Compose project. The playbook uses raw commands for the minimal images and checks curl on all three containers.

~~~sh
ansible-galaxy collection install community.docker
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml
ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml
~~~

The second recap should show changed=0, unreachable=0 and failed=0 for each container. A container recreation discards runtime package installations, so reapply after rebuilding.

[First execution](docs/evidence/first-run.txt) · [Second execution](docs/evidence/second-run.txt) · [Recaps](docs/evidence/ansible.txt)

### Stockholm deployment

**Temporary demo — 22 to 29 December 2026.** [Open the HTTPS application](https://51.20.41.100/) · [PHP health endpoint](https://51.20.41.100/api/health). The instance is scheduled to terminate at **06:27 UTC on 29 December 2026** (11:27 Pakistan time). Treat this address as expired after that deadline. AWS may reassign the IP. Use the screenshots and local Compose instructions after expiry. Use disposable test credentials only.

| Setting | Verified configuration |
| --- | --- |
| Region and zone | Stockholm, eu-north-1b |
| Host | Ubuntu Server 24.04 LTS, t3.small, 2 vCPUs and 2 GiB RAM |
| Storage | Encrypted 20 GiB gp3 volume, delete on termination |
| Inbound traffic | TCP 22 from the administrator’s single IPv4 /32, TCP 80 and 443 from 0.0.0.0/0 |
| Application | Nginx redirects HTTP to HTTPS, proxies to loopback port 8080 and limits requests. PHP and Gunicorn remain internal. |
| Lifetime | A persistent UTC systemd timer powers off the host. EC2 terminates on OS shutdown. A separate timer checks certificate renewal twice daily. |

[Deployment procedure](deploy/ec2/README.md) · [Compose override](compose.ec2.yaml) · [Integration gate for the deployed revision](https://github.com/Doc-Mic/GTD-DevOps-Capstone/actions/runs/50990204835)

The instance received only the 24 required fields from the authorized archive via SSH. The data file remains outside the checkout, mounted read-only and inaccessible as a web resource. The external browser test verified HTTPS, comparison and scoring, a secure session, saved results after a fresh login, and mobile width. The second EC2 Ansible execution reported three hosts with zero changes and zero failures.

Five requests per route after one warm-up gave median times to response headers of **180.6 ms** for PHP health and **1137.3 ms** for the full held-out selection. These are client-side measurements including network delay. They are not throughput or concurrency tests.

[Public verification](docs/evidence/ec2-release.txt) · [Timings](docs/evidence/ec2-latency.json) · [Container status and timers](docs/evidence/ec2-host.txt) · [EC2 Ansible run 1](docs/evidence/ec2-ansible-1.txt) · [Run 2](docs/evidence/ec2-ansible-2.txt)

The [EC2 release check](docs/evidence/ec2-gate.txt) rejected an isolated staging copy containing an extra file, then verified the installed 50-file release against GitHub. The running services stayed healthy during this test.

**EC2 console · inbound rules**

The SSH source is masked for privacy. The /32 rule allows one administrator address. The web ports are public.

![AWS console showing the security group inbound rules](docs/evidence/ec2-console.png)

**Public browser verification**

![Chrome showing the EC2 address, the historical totals and all three holdout scores](docs/evidence/ec2-browser.png)

![AWS CLI instance, security group, encrypted disk and termination behavior. Administrator IP redacted.](docs/evidence/ec2-infrastructure.png)

![Live research application on EC2](docs/evidence/ec2-dashboard.png)

## 6. Manuscript and citation

Muhammad Irfan, “Global Terrorism Dynamics: A Data-Driven Analysis of 181,691 Incidents,” unpublished manuscript prepared for *IEEE Transactions on Computational Social Systems*, 2026.

- [Journal PDF](paper/Journal_Manuscript.pdf) and [journal LaTeX](paper/Journal_Manuscript.tex) · 12 pages, 34 references, IEEEtran journal format.
- [Extended course PDF](paper/IEEE_GTD_Paper.pdf) and [extended LaTeX](paper/IEEE_GTD_Paper.tex) · 17 pages, 36 references, additional figures and annual appendix.
- [Overleaf project ZIP](paper/Overleaf_GTD.zip) and [separate footnote and caption sheets](paper/Submission_Sheets.pdf). In Overleaf, choose **New project** > **Existing project (.zip)**, select the ZIP, and compile `main.tex` with pdfLaTeX. Compile `Submission_Sheets.tex` separately for the two supplemental pages. Both editions embed their graphics and references. Both manuscript PDFs were compiled and downloaded from Overleaf on 22 December 2026. The separate submission sheets were compiled locally with pdfLaTeX.
- [Journal author instructions](https://www.ieeesmc.org/publications/transactions-on-computational-social-systems/information-for-authors/) describe a normal ten-page paper with up to two chargeable additional pages. The paper has not been submitted.

The methodology subsection “System Architecture, DevOps Pipeline & Reproducibility” explains how application tests and historical validation differ.
