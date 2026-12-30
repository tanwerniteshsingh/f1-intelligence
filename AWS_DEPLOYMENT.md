# F1 Intelligence — AWS Deployment Guide (simple: Elastic Beanstalk + RDS)

This guide explains, step by step, how to deploy the **F1 Intelligence** project to AWS using the simplest possible setup:

- **Amazon RDS PostgreSQL** — the database (created once via the AWS console).
- **AWS Elastic Beanstalk (Docker platform)** — builds the Docker image from the repo `Dockerfile` and runs the Streamlit app. The environment is connected to the GitHub repository, so every push to `main` automatically redeploys.
- **GitHub Actions** (CI) — runs the test suite (`pytest -q`) and a Docker build check on every push and pull request.

No AWS CLI scripts, task definitions, VPC or load balancer need to be created manually.

---

## Architecture

```
GitHub (main branch)
 │
 ├─ GitHub Actions CI   (.github/workflows/ci.yml)
 │    └─ pytest -q + docker build
 └─ AWS Elastic Beanstalk (Docker platform)
      ├─ Source: GitHub (repo: tanwerniteshsingh/f1-intelligence, branch: main)
      ├─ Builds the Docker image from the repo Dockerfile
      ├─ Runs the container; env vars: DATABASE_URL, INIT_DB=true, PORT=8501, OPENCODE_API_KEY
      ├─ Environment URL, e.g. http://f1-intelligence.us-east-1.elasticbeanstalk.com
      └─ On push to main → EB redeploys automatically
Amazon RDS PostgreSQL  (database: f1_intelligence)
```

The app container's entry script (`scripts/start.sh`) applies the database schema (`database/schema.sql` + `analytics/views/*.sql`) at startup because `INIT_DB=true` is set in the environment properties. Sensitive values (`DATABASE_URL`, `OPENCODE_API_KEY`) are set as Elastic Beanstalk environment properties.

---

## Files used by this deployment

| File | Purpose |
|---|---|
| `.github/workflows/ci.yml` | CI: unit tests (Python 3.13) + Docker image build, on every push and pull request |
| `AWS_DEPLOYMENT.md` | This document |

---

## Prerequisites

- An AWS account.
- The GitHub repository (`tanwerniteshsingh/f1-intelligence`) with permission to add the repository as an Elastic Beanstalk source.
- (Optional, for running tests locally) Python 3.13.

---

## Step 1 — Create the Amazon RDS PostgreSQL database

1. Open the **RDS** console in your AWS region.
2. Go to **Databases → Create database**.
3. Configure:
   - **Engine**: PostgreSQL (use the default version)
   - **DB instance class**: `db.t3.micro` (cheapest option)
   - **DB name**: `f1_intelligence`
4. Create the database.

After creation, note:

- The **endpoint** (e.g. `f1-intelligence-db.xxxxx.us-east-1.rds.amazonaws.com`)
- The **master user** (default: `admin`) and its **password** (set at creation)

Build the connection string (the app expects a SQLAlchemy URL):

```
postgresql+psycopg://admin:<your-password>@<endpoint>:5432/f1_intelligence
```

---

## Step 2 — Create the Elastic Beanstalk environment (Docker platform)

1. Open the **Elastic Beanstalk** console.
2. **Create application** → application name: `f1-intelligence` → **Create**.
3. **Create environment**:
   - **Environment name**: `f1-intelligence`
   - **Platform**: **Docker**
   - **Region**: your AWS region
   - **Source**: **GitHub** → connect the repository `tanwerniteshsingh/f1-intelligence`, branch `main`.
4. Configure the environment properties (in the environment's **Configuration** / environment properties):

   | Property | Value |
   |---|---|
   | `DATABASE_URL` | the connection string from Step 1 |
   | `INIT_DB` | `true` (container start applies the DB schema) |
   | `PORT` | `8501` |
   | `OPENCODE_API_KEY` | your OpenCode API key |

5. Create the environment. Elastic Beanstalk builds the Docker image from the repo `Dockerfile` and starts the container. Wait for the environment to become **Ready**.

The environment URL is shown on the environment's **Dashboard** (e.g. `http://f1-intelligence.us-east-1.elasticbeanstalk.com`).

> **Important:** the `OPENCODE_API_KEY` is a secret. For production, store it in AWS Secrets Manager and reference it from the environment; for this simple setup, setting it as an environment property is fine (it is visible in the EB console).

---

## Step 3 — CI (GitHub Actions)

The CI workflow (`.github/workflows/ci.yml`) runs automatically on every push and every pull request:

- **Job `test`** — Python 3.13, installs `requirements.txt`, runs `pytest -q` (the project has 40 tests).
- **Job `docker`** — builds the Docker image (`docker build -t f1-intelligence:ci .`).

If a push fails CI, fix the failure before merging.

The CD is handled by Elastic Beanstalk's GitHub integration: every push to `main` redeploys the environment automatically.

---

## Step 4 — Initialize the data

The database schema (tables + analytics views) is applied automatically when the app container starts (because `INIT_DB=true`).

To load the actual F1 data (races, results, pit stops, sessions, laps), run the ETL pipeline against the RDS database from a machine with network access to the RDS instance:

```bash
# Get the database connection string from RDS (or copy it from Step 1)
export DATABASE_URL="postgresql+psycopg://admin:<your-password>@<endpoint>:5432/f1_intelligence"

# Load the data (requires internet access to the Jolpica/OpenF1 APIs)
python -m data_pipeline.main
```

The pipeline entry point is `python -m data_pipeline.main` (see the project `README.md`). It populates circuits, races, drivers, constructors, results, pit stops, sessions and laps.

---

## Step 5 — Verify the deployment

1. Open the Elastic Beanstalk environment URL (e.g. `http://f1-intelligence.us-east-1.elasticbeanstalk.com`). The Streamlit app should load (Overview, Driver Intelligence, Constructor Intelligence, Race Archive, AI Race Engineer pages).
2. In the EB console, open the environment's **Logs** (or **Health**) to check container logs.
3. Confirm the schema was applied (the container start runs `python -m database.init_db` because `INIT_DB=true`).

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Environment stuck in `Updating`/`Launching` | Check the environment's logs in the EB console. |
| App unreachable via the environment URL | Check the environment's health; the container should listen on port 8501 (`PORT=8501`). |
| App shows "Database is not configured" | `DATABASE_URL` environment property is missing or wrong. |
| DB connection errors | Check the RDS security group / network access and the `DATABASE_URL` value. |
| Container logs missing | Open the environment's **Logs** in the EB console. |
| ETL produces no data | Run the pipeline (Step 4) from a machine with internet access; check the console for API errors. |

---

## Deploying without the GitHub integration (manual alternative)

If you prefer to deploy manually:

1. Build and push the image to ECR (or any registry).
2. Create an Elastic Beanstalk environment with the source set to that image (via `Dockerrun.aws.json` or the EB CLI).

For a resume, the GitHub-connected setup above is the recommended path.
