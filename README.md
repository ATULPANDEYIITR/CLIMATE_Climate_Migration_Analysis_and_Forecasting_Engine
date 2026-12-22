# CLIMATE: Climate Migration Analysis and Forecasting Engine

CLIMATE is a Python toolkit for validating regional climate and migration observations, summarizing historical coverage, fitting regional baseline models, and estimating net migration under future climate scenarios supplied by the analyst.

> **Responsible use:** This is an exploratory decision-support tool, not a causal model. Forecasts are conditional on user-provided scenarios and the historical dataset. They are not proof that climate conditions caused migration and are not individual-level predictions. The example dataset is synthetic and must not be presented as observed evidence.

## Capabilities

- Validate UTF-8 CSV datasets, required columns, numeric ranges, finite values, row limits, and unique region-year keys.
- Summarize observation counts and historical coverage by region.
- Fit a separate standardized ridge-regression baseline for each region.
- Evaluate the latest historical period using a chronological holdout where at least five training observations remain.
- Forecast annual net migration from explicit future climate and population-exposure scenarios.
- Expose the same data contract through the CLI and versioned HTTP API.
- Run linting, tests, and package builds through GitHub Actions.

## Requirements

- Python 3.11 or newer.
- A UTF-8 CSV dataset following the schema below for real analysis.
- Docker Engine and Docker Compose only for container deployment.

## Installation

From the repository root:

```bash
python -m venv .venv
```

Activate the virtual environment, then install the package and development tools.

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

**Linux / macOS**

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Runtime dependencies are also listed in `requirements.txt`. Package metadata in `pyproject.toml` is the source of truth for installation and dependency bounds.

## Dataset schema

The input is a UTF-8 CSV file with these required, case-sensitive columns.

| Column | Meaning | Unit / allowed values |
| --- | --- | --- |
| `year` | Calendar observation year | Integer, 1900-2200 |
| `region` | Stable region name or ID | Non-empty text, up to 120 characters |
| `temperature_anomaly_c` | Temperature anomaly | Degrees Celsius, -20 to 20 |
| `precipitation_anomaly_pct` | Precipitation anomaly | Percent, -100 to 1000 |
| `drought_index` | Standardized drought indicator | -10 to 10 |
| `population_exposed` | Population exposed to the reported climate conditions | People, 0 to 1 trillion |
| `net_migration` | Annual net migration | People; positive is net inflow, negative is net outflow |

Each `(region, year)` pair must be unique. Keep geographic boundaries, population basis, time intervals, and migration accounting methods consistent within each region. These definitions cannot be inferred by the engine. Review [the full data contract](docs/data-contract.md) before using a dataset.

Technical guardrails include a 100 MiB file limit, one million data rows, finite numeric values, and the ranges above. These limits do not establish scientific validity or data comparability.

## Quick start

The following fixture is synthetic and exists only to demonstrate the command flow.

```bash
climate-migration validate examples/synthetic_demo.csv
climate-migration analyze examples/synthetic_demo.csv
climate-migration train examples/synthetic_demo.csv
climate-migration forecast examples/synthetic_demo.csv examples/future_scenarios.json
```

Equivalent module commands are available:

```bash
python -m climate_migration validate examples/synthetic_demo.csv
```

### CLI commands

| Command | Purpose |
| --- | --- |
| `validate DATASET.csv` | Check file format and records without fitting a model. |
| `analyze DATASET.csv` | Report observation counts and year ranges by region. |
| `train DATASET.csv` | Fit regional models and report temporal holdout metrics when available. |
| `forecast DATASET.csv SCENARIOS.json` | Fit models and estimate net migration for future scenarios. |

The forecast JSON file must contain a list of objects with `year`, `region`, `temperature_anomaly_c`, `precipitation_anomaly_pct`, `drought_index`, and `population_exposed`. Scenario years must be later than the latest observation for the corresponding region. A maximum of 1,000 scenarios is accepted per request.

CLI results are JSON on standard output. Invalid input returns exit code 2 and writes an actionable error to standard error.

## Modelling method and interpretation

The baseline is a separate ridge-regression model for each region. It uses year offset, temperature anomaly, precipitation anomaly, drought index, and log-transformed exposed population. Numeric features are standardized using training-period statistics only. The default ridge penalty is 1.0.

For regions with enough history, the latest 20% of observations (at least one row) are held out in chronological order. The training partition must retain at least five observations. Mean absolute error (MAE) and root mean squared error (RMSE) are reported in people. Each regional result is also compared with a last-observation persistence benchmark that repeats the final training-period migration value across the holdout. `ridge_mae_improvement_vs_persistence_people` is positive when ridge regression has lower MAE than that benchmark and negative when it performs worse. The final model is then fitted on all historical observations in that region.

A temporal holdout is an internal check, not evidence of external validity. Model quality depends on observation count, measurement consistency, omitted drivers, structural changes, and scenario assumptions. The system does not produce confidence intervals, causal estimates, or policy recommendations.

## HTTP API

Start the service after installation.

**Windows PowerShell**

```powershell
$env:CLIMATE_DATA_PATH = "C:\data\climate_migration.csv"
uvicorn climate_migration.api:app --host 127.0.0.1 --port 8000
```

**Linux / macOS**

```bash
export CLIMATE_DATA_PATH=/data/climate_migration.csv
uvicorn climate_migration.api:app --host 127.0.0.1 --port 8000
```

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Service name and operational endpoint links. |
| `GET` | `/health` | Public liveness probe and whether a dataset file is configured. |
| `GET` | `/ready` | Public readiness probe that verifies the dataset can be loaded. |
| `GET` | `/api/v1/summary` | Historical dataset summary. |
| `POST` | `/api/v1/train` | Fit regional models and return temporal holdout metrics. |
| `POST` | `/api/v1/forecast` | Forecast supplied future scenarios. |
| `GET` | `/docs` | Interactive OpenAPI documentation. |

Example forecast request:

```json
{
  "scenarios": [
    {
      "year": 2020,
      "region": "Demo Region",
      "temperature_anomaly_c": 0.85,
      "precipitation_anomaly_pct": -11.0,
      "drought_index": -1.1,
      "population_exposed": 19000
    }
  ]
}
```

The API returns HTTP 503 when the configured dataset cannot be loaded and HTTP 422 for invalid training or forecast requests. Validation errors include field locations and messages without echoing rejected input values. `/health` is a liveness probe; `/ready` checks the configured CSV and returns HTTP 503 when it is missing or invalid.

Set `CLIMATE_API_KEY` to require authentication on `/api/v1/summary`, `/api/v1/train`, and `/api/v1/forecast`. The configured key must contain at least 32 characters. Clients can send the key in `X-API-Key` or as a Bearer token. The root, liveness, and readiness routes remain public for platform health checks. When the variable is absent, the analysis routes are unauthenticated for local development. Set a strong secret before any shared or public deployment, store it in the host's secret manager, and never commit it. Generate a suitable key locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Add the generated value as a secret named `CLIMATE_API_KEY` in the hosting platform; do not paste it into repository files. The service does not implement user accounts or per-user authorization.

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `CLIMATE_DATA_PATH` | `data/climate_migration.csv` | Path to the historical CSV dataset. |
| `CLIMATE_API_PORT` | `8000` | Host port mapped to the API container. |
| `CLIMATE_API_KEY` | Empty | Optional API key. Set a strong secret to protect analysis routes. |

Copy `.env.example` to `.env` and adjust the values for local container use. `.env` and local data files are ignored by Git. Never put credentials in a dataset or commit a private dataset.

## Architecture

```text
CSV observations / scenario JSON
             |
             v
      schema validation
             |
             v
      data integrity checks
             |
             v
     regional model training
       /             \
      v               v
 temporal holdout   full-data model
      metrics            |
                         v
                 future scenarios
                         |
                         v
               conditional estimates

          CLI                FastAPI
           \                  /
            \                /
              engine package
```

- `schema.py`: observation and scenario contracts.
- `data.py`: CSV loading, row limits, and duplicate checks.
- `model.py`: feature transformation and ridge regression.
- `engine.py`: summaries, temporal evaluation, training, and forecasting.
- `cli.py`: command-line interface.
- `api.py`: HTTP interface and request validation.
- `tests/`: data, engine, CLI, and API coverage.

## Tests and quality checks

Install development dependencies, then run:

```bash
ruff check .
pytest
python -m pip wheel . --no-deps --wheel-dir dist
```

GitHub Actions runs linting, tests, and a wheel build on Python 3.11, 3.12, and 3.13 for pushes and pull requests targeting `main`.

## Container deployment

Place the historical file at `data/climate_migration.csv`. Copy `.env.example` to `.env`, then run:

```bash
docker compose up --build -d
```

The API is published on `http://127.0.0.1:8000` by default. Check `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/ready`. The dataset directory is mounted read-only. The Compose port is bound to localhost, not every network interface. The image runs as a non-root user, and the Compose service drops Linux capabilities and uses a read-only root filesystem. This is a container configuration only; this repository does not provision a cloud host or publish a live service.

## Vercel deployment

The repository includes a root `app.py` entrypoint and declares FastAPI in `requirements.txt` and `pyproject.toml`. Vercel currently detects FastAPI projects from these dependency manifests and serves the exported `app` instance as a Python Function. Import the GitHub repository into a Vercel project and keep the project root at the repository root.

For a demonstration deployment only, set `CLIMATE_DATA_PATH=examples/synthetic_demo.csv`. This intentionally uses labelled synthetic observations; it is not a substitute for a real dataset. Before deploying, generate a key with `python -c "import secrets; print(secrets.token_urlsafe(32))"` and add it as a Vercel environment secret named `CLIMATE_API_KEY` for Preview and Production. Do not place it in Git. Then deploy. Verify `/health` and `/ready`, and call `/api/v1/summary` with the `X-API-Key` header. The example CSV is bundled with the repository, so it can be read by the function. Do not assume local disk is persistent on a serverless host; a real dataset should be connected through a suitable managed data source or secure object storage.

Vercel account/team approval and project creation are external account actions. This repository change does not create a Vercel project or assert that a live deployment exists. Review current hosting limits and pricing before enabling public traffic.

## Troubleshooting


- **`Cannot access dataset`**: check `CLIMATE_DATA_PATH`, file permissions, and whether the file exists inside the container.
- **`missing required columns`**: compare the CSV header with the data contract; column names are case-sensitive.
- **`Duplicate region-year`**: resolve duplicate records or define a consistent aggregation rule before loading.
- **`at least 5 are required`**: provide at least five valid observations for every region included in model training.
- **No holdout metrics**: provide enough observations for a 20% holdout while retaining at least five training rows.
- **Scenario year must be later**: forecast only years later than the latest observation for that region.
- **Unreliable estimates**: verify units and source definitions, examine structural breaks and omitted drivers, and compare against an appropriate non-climate baseline before interpretation.

## Scope and responsible use

CLIMATE does not download climate data, generate climate scenarios, infer causal effects, estimate individual migration, geocode regions, or issue migration-policy recommendations. Users are responsible for lawful dataset use, privacy requirements, source provenance, missing-data treatment, geographic harmonization, and expert review. Synthetic example data must not be cited as real-world evidence.
