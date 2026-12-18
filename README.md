# 🌾 Apna Anaj — Farmer Price Forecast

A web app that helps farmers understand **agricultural commodity price trends**, see a
**forecast of future prices**, and get a simple **sell / hold recommendation**.

- Crops: wheat, rice, soybean, cotton, onion
- Languages: English and Hindi (toggle in the header)
- **Data: sample data.** Prices are illustrative, not real market rates. The app is built so
  real mandi data can be loaded (see [Use real data](#use-real-government-mandi-data)).

## Architecture (three tiers)

```
 Farmer's browser
        │  HTTP :80
        ▼
┌──────────────────────┐   /api/*    ┌────────────────────────┐   SQL    ┌──────────────────┐
│ TIER 1  Presentation │ ──────────► │ TIER 2  Application    │ ───────► │ TIER 3  Data     │
│ Nginx + HTML/CSS/JS  │             │ FastAPI (Python)       │          │ PostgreSQL       │
│ (Chart.js charts)    │ ◄────────── │ forecasting engine     │ ◄─────── │ crops, prices    │
└──────────────────────┘    JSON     └────────────────────────┘          └──────────────────┘
        each tier = its own Docker container, wired together by docker-compose
```

| Tier | Folder | What it does |
|---|---|---|
| 1 Presentation | `frontend/` | Dashboard: crop picker, price + forecast chart, advice card, best months to sell |
| 2 Application | `backend/` | REST API + forecasting model (numpy/pandas) + sell/hold logic |
| 3 Data | PostgreSQL container | Stores crops and daily prices (3 years of sample history) |

**DevOps pieces:** Docker (one image per tier) · docker-compose · GitHub Actions CI (tests + image
build) and CD (auto-deploy) · Terraform (AWS EC2 as code) · health checks · non-root containers.

### How the forecast works (plain language)
1. Take the log of daily prices (so changes are in percentages).
2. Fit a **trend** plus **yearly seasonal waves** (e.g. onion is dear in the lean season), giving
   recent data more weight.
3. Model the leftover "shock" so a recent price jump fades out gradually.
4. Show the forecast with an **80% likely range** that widens further into the future.
5. **Backtest**: hide the last 30 days, forecast them, compare with reality → shown to the farmer as
   "off by about X%" and used for the High / Medium / Low confidence label.
6. **Advice**: if the best expected price in the period is ≥ 3% above today → *Hold for N days*;
   if prices are expected to stay flat or fall → *Sell now*; otherwise → *No big change*.

---

## Step 1 — Run it on your laptop (5 minutes)

Install **Docker Desktop** (docker.com) and **Git**, then:

```bash
git clone <your-repo-url> apna-anaj
cd apna-anaj
cp .env.example .env          # then edit .env and set a password
docker compose up --build
```

Open **http://localhost** → the website.
Open **http://localhost/docs** → interactive API documentation (great for a demo).
Check health: **http://localhost/api/health** → `{"status":"ok"}`.

Stop with `Ctrl+C`; remove everything with `docker compose down -v`.

## Step 2 — Run the tests

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
```

## Step 3 — Run without Docker (optional, for development)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload            # uses a local SQLite file; API at http://localhost:8000/docs
# in another terminal, serve the frontend:
cd ../frontend && python -m http.server 5500
```
When the frontend is not behind Nginx, `/api` calls will not reach the API. For development
simply use Step 1 (Docker), which wires everything up.

## Step 4 — Put the code on GitHub

```bash
git init && git add . && git commit -m "Apna Anaj: three-tier price forecast app"
git branch -M main
git remote add origin https://github.com/<you>/apna-anaj.git
git push -u origin main
```
The **CI** workflow now runs on every push (Actions tab): tests → JS check → Docker build.

## Step 5 — Deploy live on AWS

### Option A: with Terraform (recommended, shows "Infrastructure as Code")

Prerequisites: AWS account, [AWS CLI](https://aws.amazon.com/cli/) configured (`aws configure`),
[Terraform](https://developer.hashicorp.com/terraform/install), and an **EC2 key pair** created in the
AWS console (EC2 → Key Pairs) in the region `ap-south-1` (Mumbai). The repo must be **public** so the
server can clone it.

```bash
cd infra/terraform
cat > terraform.tfvars <<'EOF'
key_name         = "my-keypair-name"
ssh_allowed_cidr = "YOUR.PUBLIC.IP/32"      # find it by searching "what is my ip"
repo_url         = "https://github.com/<you>/apna-anaj.git"
db_password      = "use-a-long-random-password"   # avoid quotes and $ characters
EOF
terraform init
terraform plan
terraform apply          # type "yes"
```
Wait 3–5 minutes (the server installs Docker and starts the app), then open the `website_url`
that Terraform prints. **Cost:** a t3.small is roughly a few US dollars a month; run
`terraform destroy` after your demo to stop charges.

### Option B: manually in the AWS console
1. EC2 → Launch instance → **Amazon Linux 2023**, `t3.small`, choose your key pair.
2. Security group: allow **HTTP (80)** from anywhere and **SSH (22)** from your IP only.
3. SSH in and run:
   ```bash
   sudo dnf install -y docker git && sudo systemctl enable --now docker
   sudo mkdir -p /usr/local/lib/docker/cli-plugins
   sudo curl -SL https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 \
        -o /usr/local/lib/docker/cli-plugins/docker-compose && sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
   sudo git clone https://github.com/<you>/apna-anaj.git /opt/apna-anaj && cd /opt/apna-anaj
   sudo cp .env.example .env && sudo nano .env      # set the password
   sudo docker compose up -d --build
   ```
4. Open `http://<server-public-ip>`.

## Step 6 — Automatic deployment (CD)

In GitHub: **Settings → Secrets and variables → Actions → New repository secret**

| Secret | Value |
|---|---|
| `EC2_HOST` | the server's public IP (`terraform output public_ip`) |
| `EC2_SSH_KEY` | full contents of the private key (`.pem`) file for the key pair |

From now on: **push to `main` → CI passes → server pulls the code and restarts the containers →
smoke test hits `/api/health`.** (Deployment workflow: `.github/workflows/deploy.yml`; you can also
run it by hand from the Actions tab.)

## Use real government mandi data

`backend/ingest_agmarknet.py` loads prices from the data.gov.in mandi API.
Get a free API key at data.gov.in, then (against a running database):

```bash
export DATA_GOV_API_KEY=your_key
export DATABASE_URL=postgresql+psycopg2://apna:<password>@localhost:5432/apnaanaj   # publish the db port first
python ingest_agmarknet.py --state Maharashtra
```
That API returns only the current day's prices, so schedule it daily (cron) to build up history,
or load a historical CSV from Agmarknet. Before switching to real data, clear the sample rows from the
`prices` table so real and sample prices are not mixed (otherwise the app seeds sample data only when
the database has no crops at all). Note the script was written without live API access, so check the
field names on the first run.

## Project layout

```
apna-anaj/
├── frontend/                 Tier 1: index.html, style.css, app.js, i18n.js, nginx.conf, Dockerfile
├── backend/                  Tier 2
│   ├── app/main.py             API endpoints
│   ├── app/forecast.py         forecasting + advice engine
│   ├── app/sample_data.py      sample price generator
│   ├── app/models.py, db.py    database tables / connection (Tier 3 access)
│   ├── app/seed.py             loads sample data on first start
│   ├── tests/                  pytest tests (engine + API)
│   └── Dockerfile
├── docker-compose.yml        runs db + backend + frontend
├── infra/terraform/          AWS EC2 as code
└── .github/workflows/        ci.yml (test + build), deploy.yml (CD)
```

## API

| Endpoint | Returns |
|---|---|
| `GET /api/health` | app + database status |
| `GET /api/crops` | crops with current price and 30-day change |
| `GET /api/prices/{crop}?days=180` | price history and 52-week stats |
| `GET /api/forecast/{crop}?horizon=30` | forecast, 80% range, advice, backtest error, confidence |
| `GET /api/seasonality/{crop}` | average price index per month |

## Honest limitations (say these in the demo, it builds trust)
- Uses **sample data** until real data is loaded; forecasts on real markets will be less accurate.
- The model uses past prices only. It does not know about weather, MSP announcements, export bans
  or festivals. A next step is adding those as inputs.
- Single market average per crop; real mandis differ by location.
- Single server, no HTTPS or custom domain yet (next steps: Route 53 + ACM/Let's Encrypt, or a
  load balancer with an RDS database).
