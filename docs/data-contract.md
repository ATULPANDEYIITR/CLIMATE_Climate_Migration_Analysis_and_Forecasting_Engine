# Data contract

The input file is UTF-8 CSV. A UTF-8 byte-order mark is accepted. Column names are case-sensitive. The following columns are required; additional columns are ignored.

| Column | Required | Meaning | Validation |
| --- | --- | --- | --- |
| `year` | Yes | Calendar observation year | Integer, 1900-2200 |
| `region` | Yes | Stable region name or identifier | Non-empty, at most 120 characters |
| `temperature_anomaly_c` | Yes | Temperature anomaly | Finite, -20 to 20 °C |
| `precipitation_anomaly_pct` | Yes | Precipitation anomaly | Finite, -100 to 1000 percent |
| `drought_index` | Yes | Standardized drought indicator | Finite, -10 to 10 |
| `population_exposed` | Yes | Population exposed to reported climate conditions | Finite, 0 to 1 trillion people |
| `net_migration` | Yes | Annual net migration | Finite, absolute value no greater than 1 trillion people |

Positive `net_migration` means net inflow; negative means net outflow. The source dataset must use a consistent geographic definition, population basis, time interval, and migration accounting method across years within a region. These harmonization decisions cannot be inferred from the CSV values alone and remain the dataset provider's responsibility.

Each `(region, year)` pair must be unique. The loader rejects missing required columns, duplicate column names, invalid numeric values, infinite values, out-of-range values, duplicate region-years, empty datasets, files over 100 MiB, and datasets over one million rows.

At least five observations are required per region to fit a baseline. The engine attempts a latest-period temporal holdout when the resulting training partition still contains at least five rows. Otherwise, it reports that holdout metrics are unavailable for that region. Where holdout metrics exist, ridge-regression MAE and RMSE are compared with a last-observation persistence benchmark. A positive `ridge_mae_improvement_vs_persistence_people` means the ridge model has lower MAE than the persistence baseline; a negative value means it performs worse. Forecast scenarios must be later than that region's latest historical observation.

The allowed numerical ranges are input guardrails, not scientific validity thresholds. Users must verify source definitions, units, coverage, missingness, revisions, and comparability before interpreting results.

## API security

When `CLIMATE_API_KEY` is set, the `/api/v1/summary`, `/api/v1/train`, and `/api/v1/forecast` endpoints require the key in `X-API-Key` or `Authorization: Bearer`. The `/`, `/health`, and `/ready` endpoints remain public for service discovery and health probes. If the key is not configured, analysis endpoints are unauthenticated; this mode is intended only for local development. Store deployment keys in the host's secret manager and never commit them.
