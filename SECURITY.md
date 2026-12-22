# Security policy

## Supported versions

Security fixes are applied to the current `main` branch. Older snapshots are not guaranteed to receive fixes.

## Reporting a vulnerability

Do not publish credentials, personal data, or exploit details in a public issue. Use GitHub's private vulnerability reporting feature for this repository when available. Otherwise, contact the repository owner through the GitHub profile and share only the minimum information needed to reproduce the issue.

## Deployment safeguards

- Set a randomly generated `CLIMATE_API_KEY` of at least 32 characters in the deployment platform's secret manager.
- Never commit `.env`, access tokens, API keys, or private datasets.
- Keep real datasets outside the public repository and exclude local `data/` from deployment bundles.
- Keep the API behind authentication and appropriate network controls. The `/health` and `/ready` endpoints are intentionally public for health probes.
- The Compose service binds to `127.0.0.1` by default; do not expose it on a public interface without a secured reverse proxy.
- Treat forecasts as exploratory conditional estimates, not causal evidence or individual migration predictions.

## API validation and authentication

Configured analysis routes require `CLIMATE_API_KEY`; keys shorter than 32 characters are rejected. API request-validation errors return field location and error messages only, without reflecting invalid input values. Keep the secret in the deployment platform's secret manager. Do not expose analysis endpoints publicly when authentication is disabled.
