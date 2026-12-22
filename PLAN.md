# Delivery plan

## Project purpose

CLIMATE is a reproducible analysis and forecasting engine for exploring how observed climate indicators relate to regional net migration. It accepts a documented CSV dataset, validates it, fits a separate regularized baseline model for each region, evaluates the model on the latest historical observations when enough data is available, and estimates outcomes for explicitly supplied future climate scenarios.

The engine is an exploratory decision-support tool. It does not establish causality, predict individual movement, replace demographic expertise, or supply climate scenarios. Forecasts are conditional on user-supplied assumptions and data quality.

## Definition of done

- [x] Installable Python package with declared and bounded dependencies.
- [x] CSV schema, row validation, duplicate detection, finite-value checks, and actionable errors.
- [x] Region-specific ridge-regression baseline with deterministic preprocessing.
- [x] Chronological holdout evaluation that does not train on held-out observations.
- [x] Future scenario validation and forecast output with clear units and limitations.
- [x] CLI commands for validation, summary, training, and scenario forecasting.
- [x] FastAPI root, liveness, readiness, summary, training, and forecast endpoints with optional API-key protection.
- [x] Unit and integration tests covering normal, invalid, and boundary cases (32 tests).
- [x] CI workflow for Python 3.11, 3.12, and 3.13; Ruff, tests, pip-audit, CLI smoke tests, and wheel build pass.
- [x] Container configuration and environment example without credentials.
- [x] README, changelog, gitignore, and continuity notes updated.
- [x] Fresh GitHub Actions checkout, dependency installation, test, and package build completed successfully on all supported Python versions.
- [ ] Release tag: the available GitHub write interface does not expose tag creation. The original commit is preserved by the `backup-before-agent` branch.

## Prioritized milestones

### P0 - Repository safety and baseline
- [x] Verify repository access and default branch.
- [x] Preserve the original commit before editing.
- [x] Inspect tracked files, history, issues, pull requests, and workflows.
- [x] Record baseline and tool limitations.

### P1 - Data and modelling core
- [x] Define the CSV contract and data validation.
- [x] Implement region-wise ridge regression using explicit climate and exposure features.
- [x] Implement chronological holdout metrics and future-scenario validation.
- [x] Keep synthetic data clearly separated from real observations.

### P2 - Interfaces
- [x] Add a CLI for validate, analyze, train, and forecast workflows.
- [x] Add a FastAPI service with health and versioned API endpoints.
- [x] Return actionable errors and avoid loading or downloading external data implicitly.

### P3 - Quality and operations
- [x] Add meaningful unit and API integration tests.
- [x] Add linting, dependency bounds, CI, Dockerfile, and Compose configuration.
- [x] Review input limits, sanitized validation errors, API-key handling, security headers, and secret exclusion.
- [x] Compare temporal ridge-regression errors with a last-observation persistence benchmark.
- [x] Configure weekly Dependabot updates and a Python dependency audit.

### P4 - Documentation and verification
- [x] Document schema, units, modelling assumptions, limitations, setup, usage, API, and deployment.
- [x] Run local tests and package build.
- [x] Verify a clean GitHub Actions checkout, dependency installation, lint, tests, and builds on three Python versions.
- [x] Record final CI status and remaining blockers.
- [ ] Run Docker locally and deploy to a live host: Docker is not installed in the available local environment, and no deployment target or credentials were configured.

## Data contract

Required CSV columns:

| Column | Meaning | Unit / rule |
| --- | --- | --- |
| `year` | Observation year | Integer from 1900 through 2200 |
| `region` | Stable region identifier | Non-empty text, at most 120 characters |
| `temperature_anomaly_c` | Temperature anomaly | Degrees Celsius |
| `precipitation_anomaly_pct` | Precipitation anomaly | Percent |
| `drought_index` | Standardized drought indicator | Finite numeric value |
| `population_exposed` | Population exposed to the reported climate conditions | Non-negative people |
| `net_migration` | Observed annual net migration | People; positive means net inflow, negative means net outflow |

Each region-year pair must be unique. At least five observations per region are required to fit the baseline. Seven or more observations permit a chronological holdout evaluation when the split leaves at least five training observations.

## Modelling decisions

- Fit one ridge-regression baseline per region to avoid silently pooling unlike regional migration systems.
- Compare the temporal holdout against a baseline that repeats the last value observed in the training partition; positive `ridge_mae_improvement_vs_persistence_people` means lower MAE than persistence.
- Predict annual net migration in people, using year, temperature anomaly, precipitation anomaly, drought index, and log-transformed exposed population.
- Standardize features using training-period statistics only.
- Hold out the latest 20% (at least one row) for temporal evaluation when the training partition still has at least five rows.
- Refit the final model on all available regional observations after evaluation.
- Do not produce confidence intervals or causal interpretations without a separately justified method.
- Treat future climate inputs as explicit scenarios supplied by the user, not as forecasts generated by this project.

## Scope boundaries

No external data scraping, automatic geocoding, individual-level prediction, causal inference, migration-policy recommendations, hosted deployment, paid service, or fabricated real-world dataset is in scope. A small, clearly labelled synthetic fixture may be used only for examples and automated tests.

## Final verification record

- Original repository head: `08367d8ee87a6cbe0b3b581452b4f0df59f01d7e`.
- Original head is preserved exactly by branch `backup-before-agent`.
- Final implementation head before this documentation-only update: `6027fd28a333371975544b710f31a4dbe004b980`.
- GitHub Actions run #39 and run #41: `success` on Python 3.11, 3.12, and 3.13. Run #41 also verified `actions/checkout@v7` and `actions/setup-python@v7`. Each job passed dependency installation, Ruff, all 32 tests, `pip-audit --skip-editable`, four CLI smoke commands, and wheel creation.
- The dependency audit found an affected setuptools version in the build environment. The build and development requirements now require `setuptools>=84.1,<86`; the subsequent three-version audit passed.
- Model validation: the 32-test suite covers normal and invalid data, API authentication and readiness, input errors, model training, persistence benchmarking, forecast validation, CLI behaviour, and the Vercel entrypoint.
- No real climate/migration dataset was supplied. The only example fixture is synthetic and is not evidence.
- Docker is not installed in the current execution environment, so container build/startup was not verified locally.
- Vercel project access is still blocked by pending team authorization; no cloud deployment is live or claimed.
- No Git tag or GitHub Release was created because the available connected GitHub write operations do not include tag creation.
- Main branch remains unprotected; branch-protection configuration was not available through the connected GitHub write operations.
- Dependabot PRs #1, #2, and #3 were closed as superseded by the tested direct changes on `main`.
