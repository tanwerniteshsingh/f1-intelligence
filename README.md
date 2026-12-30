# F1 Intelligence — Technical Documentation

> Documentation generated from the source code supplied in the project archive on 23 December 2026. It describes the implementation visible in that archive; it does not claim that every workflow was executed against the user's live database.

## 1. Project overview

F1 Intelligence is a Formula 1 data and analytics application. It combines historical race data, pit-stop information, race-session lap data and selected high-frequency car telemetry. A Streamlit interface presents the data through dashboard, driver, constructor and race-archive views. An OpenCode-powered assistant (with the local Ollama client retained as an optional commented-out alternative) converts natural-language questions into SQL, validates the generated query, executes it against PostgreSQL and explains the returned records.

## 2. Technology stack

- **Python** — extraction, transformation, loading and application logic.
- **PostgreSQL** — relational storage for circuits, races, drivers, constructors, results, pit stops, sessions and laps.
- **SQLAlchemy + Psycopg** — database connectivity and SQL execution.
- **Pandas** — tabular transformation and analytical preparation.
- **Jolpica / Ergast-compatible API** — seasons, races, classifications and pit-stop records.
- **OpenF1 API** — race sessions, drivers, stints, pit-stop enrichment, laps, positions and car data.
- **FastF1 cache / Parquet** — the project uses Parquet files for high-frequency car-data traces and FastF1 is present in the dependencies/cache.
- **Streamlit + Plotly** — interactive web application and charts.
- **OpenCode Console API** — SQL generation and answer explanation (Ollama + Qwen remains available as an optional commented-out client).
- **SQLGlot** — parsing and basic validation of generated SQL.

## 3. Repository structure

```text
f1-intelligence/
├── analytics/
│   ├── queries/                 # Standalone analytical SQL queries
│   └── views/                   # SQL view definitions used by the app
├── app/
│   ├── chatbot/                 # OpenCode/Ollama clients, SQL generator, validator, orchestration
│   ├── pages/                   # Dashboard, driver, constructor, race archive, chatbot pages
│   ├── data_access.py           # Database read/query functions for the UI
│   ├── streamlit_app.py         # Streamlit entry point and navigation
│   └── theme.py                 # Shared styling and presentation helpers
├── data/
│   ├── fastf1_cache/            # FastF1 HTTP cache
│   └── telemetry/               # Cached high-frequency telemetry Parquet files
├── data_pipeline/
│   ├── cache.py                 # JSON cache helpers
│   ├── extract.py               # Jolpica extraction
│   ├── transform.py             # Data cleaning, flattening, mapping and validation
│   ├── load.py                  # PostgreSQL upserts and data loading
│   ├── main.py                  # Main ETL orchestration
│   ├── pit_stop_enrichment.py   # OpenF1 session matching and pit-stop enrichment
│   ├── telemetry.py             # OpenF1 session and lap pipeline
│   └── telemetry_trace.py       # High-frequency car-data extraction and lap slicing
├── database/
│   ├── connection.py            # Environment-based SQLAlchemy engine
│   └── schema.sql               # Relational database schema
├── requirements.txt
├── .env.example
└── README.md
```

The archive also contains an `analytics/README.md` and SQL view/query files. The root `README.md` and `.env.example` are empty in the supplied archive.

## 4. Data architecture and sources

### 4.1 Jolpica / Ergast-compatible data

`data_pipeline/extract.py` retrieves available seasons, race calendars, race results and pit stops. JSON responses are cached under `data/raw/`. The pit-stop extractor requests each race individually and stores per-race cache files, allowing a run to continue from cached races after an interruption.

The main pipeline currently declares pit-stop availability from 2011 onward. Race results are transformed into driver/constructor/race-linked records. Pit-stop durations are parsed into seconds; missing durations and durations above the configured threshold are excluded by the transformation logic. The `stop_time` field is converted to a Python time value.

### 4.2 OpenF1 enrichment and lap data

`data_pipeline/pit_stop_enrichment.py` retrieves OpenF1 race sessions, drivers, stints and pit information. It matches OpenF1 race sessions to the project's races primarily by date, with a one-day fallback. It maps OpenF1 driver numbers to the project's Jolpica driver IDs using names, permanent numbers and, where unambiguous, acronyms.

The enrichment process adds `stationary_seconds` and tyre `compound` to existing pit-stop records. The chatbot's answer rules document that stationary pit-stop measurements are only available for 2024 rounds 19–24, 2025 and 2026, while compound enrichment is available from 2023 onward. Missing enrichment values are expected and should remain NULL rather than be treated as zero.

`data_pipeline/telemetry.py` retrieves OpenF1 Race sessions, lap records and position records, then combines lap timing with stint/tyre information and maps drivers to internal IDs. The main pipeline limits OpenF1 processing to seasons from `OPENF1_FIRST_SEASON` (2023).

### 4.3 High-frequency car telemetry

`data_pipeline/telemetry_trace.py` retrieves `/car_data` for a session and driver number. It converts timestamps and numeric channels, sorts samples by timestamp and caches the result as Parquet under `data/telemetry/<session_key>/`. `get_lap_trace()` filters the session trace to a lap's start/end timestamps and adds elapsed seconds within that lap.

This high-frequency trace is stored outside the relational schema in Parquet files. The relational `laps` table stores lap-level summaries, not every high-frequency telemetry sample.

### 4.4 Sprint data

The supplied source archive does **not** contain a sprint-results extractor, sprint-results transformation, sprint-results table or sprint-results analytics view. The chatbot explicitly states that sprint points are not included. Sprint support should therefore be described as planned/not implemented, not as an existing feature.

## 5. ETL workflow

The main entry point is `python -m data_pipeline.main`. `main()` retrieves available seasons and passes them to `run_pipeline()`.

The orchestration order in `data_pipeline/main.py` is:

1. Extract seasons' races and results; extract pit stops for seasons from 2011.
2. Transform and upsert circuits.
3. Transform races, resolve `circuit_id`, and upsert races.
4. Transform and upsert drivers.
5. Transform and upsert constructors.
6. Transform results, resolve `race_id`, validate counts and refresh the results table.
7. Transform and upsert pit stops.
8. Enrich pit stops with OpenF1 stationary duration and compound information.
9. Retrieve OpenF1 race sessions and lap-level data for seasons from 2023.
10. Print a pipeline summary.

`cache.py` provides shared JSON read/write helpers. Database loading uses PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` for several dimensions and fact-like tables. The results loader instead deletes the existing results rows and inserts the supplied result snapshot in one transaction.

## 6. Database model

The supplied `database/schema.sql` defines these tables:

| Table | Grain / purpose | Key relationships |
|---|---|---|
| `circuits` | One record per circuit | Referenced by `races` |
| `races` | One record per season round | References `circuits` |
| `drivers` | One record per driver ID | Referenced by results, pit stops and laps |
| `constructors` | One record per constructor ID | Referenced by results |
| `results` | Driver classification/result record per race | References races, drivers and constructors |
| `pit_stops` | One record per driver's numbered pit stop | References races and drivers |
| `sessions` | OpenF1 race-session metadata | References races; unique session key and race ID |
| `laps` | One record per driver per lap per session | References sessions, races and drivers |

Important fields:
- `results.points` stores the points value returned by the source for the result record.
- `pit_stops.duration_seconds` represents the source pit-stop duration used by the project; `stationary_seconds` is a separate OpenF1 enrichment field.
- `laps` stores lap time, sector times, speed trap/intermediate speeds, tyre compound/age, stint, position and lap start time.
- High-frequency `car_data` samples are not represented in `schema.sql`; they are cached in Parquet.

The `analytics/views/` directory contains definitions for driver and constructor season standings, race winners, pit-stop statistics, telemetry statistics, race pit stops and session laps. The app's data-access layer queries these views and base tables.

## 7. Application

Run the application from the project root:

```bash
source .venv/bin/activate
streamlit run app/streamlit_app.py
```

The Streamlit entry point provides navigation for:
- **Overview** — dashboard and season-level summaries.
- **Driver Intelligence** — driver championship, telemetry and pit-stop analysis.
- **Constructor Intelligence** — constructor championship, telemetry and pit-stop analysis.
- **Race Archive** — race winners, pit stops, lap comparisons and lap-level/high-frequency telemetry visualisations.
- **AI Race Engineer** — natural-language questions against the database.

The application uses a dark motorsport-inspired theme with shared styling helpers in `app/theme.py`.

## 8. AI Race Engineer

The chatbot flow in `app/chatbot/chatbot.py` is:

1. Receive the user's natural-language question.
2. Generate SQL using the OpenCode Console API (OpenAI-compatible Chat Completions) and prompt/schema guidance in `sql_generator.py`.
3. Parse and validate SQL using SQLGlot and the allowlists in `sql_validator.py`.
4. Execute the query using SQLAlchemy in a read-only transaction with a 10-second statement timeout.
5. Send the returned rows to OpenCode for a concise natural-language explanation.

`opencode_client.py` calls the OpenCode Go Chat Completions endpoint at `https://opencode.ai/inference/go/openai/v1/chat/completions` with the `OPENCODE_API_KEY` loaded from `.env` (see the [OpenCode Go docs](https://opencode.ai/docs/console/go/) and [Inference API docs](https://opencode.ai/docs/console/api/inference/)). Go requests include a `User-Agent` and a stable `x-opencode-session` header as required. The local Ollama client remains in `ollama_client.py`; its imports are commented out in `chatbot.py` and `sql_generator.py` if you want to switch back. The database connection is configured through `DATABASE_URL` loaded from `.env`.

The chatbot's system prompt includes important data caveats: sprint points are not included; pit-stop and telemetry coverage varies by season; and derived values should not be presented as official F1 records without independent verification.

## 9. Setup and execution

### Prerequisites

- Python version compatible with the pinned dependencies (the development environment used Python 3.13).
- PostgreSQL database with `database/schema.sql` and the views in `analytics/views/` applied (`python -m database.init_db`).
- An OpenCode Console API key with access to the configured model (`OPENCODE_API_KEY`) for the AI Race Engineer.
- (Alternatively, Ollama installed and running with the Qwen model from `app/chatbot/ollama_client.py` pulled locally, if you switch the imports back.)

### Environment

Create a `.env` file in the project root. Use a URL for a dedicated application/database user, not a superuser:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/f1_intelligence
OPENCODE_API_KEY=your_opencode_api_key_here
```

Keep `.env` out of version control. `.gitignore` excludes `.env`, Streamlit secrets, virtual environments, caches, local data and generated files.

### Install and run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Initialise the database schema and analytics views.
# Configure DATABASE_URL in .env first.
python -m database.init_db

# Optional: load data.
python -m data_pipeline.main

# Run the web app.
streamlit run app/streamlit_app.py

# Run the test suite.
pytest -q
```

The full ETL entry point processes all seasons returned by the API. For targeted backfills, use the callable `run_pipeline(years)` deliberately; see the data-refresh warning in the improvement section before using a subset of seasons.

## 9.1 Deployment

For the full step-by-step AWS deployment guide (CI/CD included), see [AWS_DEPLOYMENT.md](AWS_DEPLOYMENT.md).

### Docker Compose (app + PostgreSQL)

Create `.env` with `OPENCODE_API_KEY` (and optionally `OPENCODE_MODEL`, `POSTGRES_PASSWORD`, `PORT`), then run:

```bash
docker compose up --build -d
```

The app is served on `http://localhost:8501`. On startup the container waits for PostgreSQL, applies `database/schema.sql` and all analytics views (when `INIT_DB=true`, which Compose sets), and starts Streamlit on `0.0.0.0:$PORT`. No database data is bundled in the image; run the ETL pipeline against the database to populate it.

### Docker (external/managed PostgreSQL)

```bash
docker build -t f1-intelligence .
docker run -p 8501:8501 \
  -e DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/f1_intelligence?sslmode=require" \
  -e OPENCODE_API_KEY="your_opencode_api_key" \
  -e INIT_DB=true \
  f1-intelligence
```

`INIT_DB=true` is safe to repeat because the schema uses `IF NOT EXISTS` and the views use `CREATE OR REPLACE`. Omit it when managing migrations separately. The app reads configuration from environment variables first, then from Streamlit secrets, so it also works on platforms that inject `PORT` and environment variables (Render, Railway, Fly.io, ECS, etc.) or Streamlit Community Cloud secrets. Use a managed PostgreSQL database; the container is stateless and writes only runtime telemetry caches to `/app/data` (mount a volume if you want to keep them).

For the AI Race Engineer, ensure the OpenCode key has access to the configured model (`OPENCODE_MODEL`, default `deepseek-v4.1-flash`) through the endpoint in `OPENCODE_BASE_URL` (default `https://opencode.ai/inference/go`).

## 10. Known data limitations

- Sprint classifications and sprint points are not implemented in the supplied code.
- Lap-level OpenF1 data starts from the configured 2023 first season; actual availability can vary by session and endpoint.
- Detailed high-frequency car data is cached per session/driver in Parquet and is not loaded into PostgreSQL.
- Pit-stop data starts in 2011 in the main ETL. OpenF1 enrichment fields have narrower coverage and can be NULL.
- Historical F1 scoring systems changed over time. A sum of stored race-result points is not automatically equivalent to an official historical championship total where sprint points, dropped scores or other sporting rules matter.
- OpenF1 session matching uses dates and a one-day fallback; matches should be audited, especially for events whose dates/time zones differ.
- The repository does not include the live PostgreSQL database, `.env`, or complete raw API cache. Automated tests cover SQL validation, the OpenCode client, the chatbot flow, database URL handling and SQL extraction.

## 11. Recommended next development steps

1. Protect the results refresh so a targeted season run cannot delete results for other seasons.
2. Reconcile the duplicate-result handling in `transform_results()` with the `UNIQUE (race_id, driver_id)` constraint in `schema.sql`.
3. Add automated tests for transformation edge cases, API pagination/cache-resume, session matching and database upserts.
4. Add explicit sprint extraction, transformation, storage and analytics before describing sprint support as complete.
5. Strengthen SQL validation and enforce database-level read-only access, row limits and query timeouts for the chatbot.
6. Add pipeline run metadata, structured logging and a report of skipped/unmatched sessions and records.
7. Improve repository hygiene: complete README and `.env.example`, expand `.gitignore`, exclude local caches/data and add a reproducible schema/view setup process.
