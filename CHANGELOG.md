# Changelog

All notable project changes are documented here.

## [0.1.0] - 2026-12-22

### Added

- Validated CSV ingestion for regional climate and net-migration observations.
- Region-specific ridge-regression baseline with chronological holdout metrics.
- User-supplied future scenario forecasting.
- CLI commands for validation, analysis, training, and forecasting.
- FastAPI health, summary, training, and forecasting endpoints.
- Unit and API tests, GitHub Actions CI, and Docker deployment configuration.
- Documentation of the data contract, assumptions, and model limitations.

## Repository hardening update - 2026-12-22

- Added optional API-key authentication for summary, model-training, and forecast endpoints, with a 32-character minimum when configured.
- Added service discovery, liveness, and dataset-readiness endpoints.
- Added HTTP security headers and generic dataset-load errors.
- Bound local Compose publishing to loopback and passed the API key through the environment.
- Added a Vercel-compatible FastAPI entrypoint and `.vercelignore` exclusions for local/private data and development artifacts.
- Added a security policy and weekly Dependabot updates for Python and GitHub Actions dependencies.
- Added a last-observation persistence benchmark to temporal holdout reports so the ridge baseline can be compared against a simple alternative.
- Extended API and model tests; added dependency audit and CLI smoke-test steps to CI.
- Cloud deployment remains pending team access approval and a deployment environment secret. No public deployment is claimed.

- The API now returns sanitized validation errors and protects analysis endpoints with an optional strong API key.
- Added `/ready`, security headers, loopback-only container publishing, and Vercel deployment exclusions.
- Added a persistence benchmark alongside ridge-regression holdout metrics.
- Upgraded setuptools requirements to patched `>=84.1,<86` after the automated audit detected vulnerable versions.

- Upgraded `actions/checkout` and `actions/setup-python` to v7 and verified the updated workflow on the full Python 3.11-3.13 matrix.
- Closed three superseded Dependabot pull requests after applying the tested changes to `main`.
