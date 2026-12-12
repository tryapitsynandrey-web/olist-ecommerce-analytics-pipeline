# Olist e-commerce analytics pipeline

[![CI](https://github.com/tryapitsynandrey-web/olist-ecommerce-analytics-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/tryapitsynandrey-web/olist-ecommerce-analytics-pipeline/actions/workflows/ci.yml)

A PostgreSQL model of the public Olist marketplace data (about 99k orders placed in Brazil between September 2016 and October 2018), a data-quality gate that stops a bad load, SQL for revenue, cohorts, delivery and reviews, and a Streamlit dashboard on top.

It is a personal portfolio project. The data is Olist's public sample, not a client's.

![Dashboard overview: KPI cards with 12-month sparklines for August 2018, monthly GMV and AOV with a period switch, top categories and states](docs/assets/dashboard-overview.png)

## What it answers

| Question | Where |
|---|---|
| How did delivered GMV and average order value move month by month? | `sql/analysis/01_revenue_and_aov_behavior.sql`, dashboard |
| Do customers come back after their first order? | `sql/analysis/02_cohorts_and_retention.sql` |
| How often are orders late, and where? | `sql/analysis/03_delivery_sla_performance.sql`, dashboard Delivery tab |
| Do late deliveries get worse reviews? | `sql/analysis/04_review_score_drivers.sql` |
| Which payment types dominate, and which get cancelled? | `sql/analysis/05_payment_type_behavior.sql` |

On the full dataset: delivered GMV peaked in November 2017 at R$ 1.15M, São Paulo customers account for 37.4% of delivered GMV, and 93.2% of delivered orders with both a delivery date and an estimated date arrived on or before the promised day. Among states with at least 500 such deliveries, Maranhão (MA) has the highest late-delivery rate, 17.4%. The dashboard computes these from the database (query results are cached for an hour).

## How it works

```mermaid
flowchart LR
    csv["8 Olist CSVs"] --> load
    subgraph tx["python -m src.pipeline: one transaction"]
        ddl["tables"] --> load["COPY"] --> dq["quality gate<br/>sql/tests"]
        dq -->|pass| keys["keys + indexes"] --> views["views"]
    end
    dq -->|fail| rb["rollback, exit 1"]
    views --> sql["sql/analysis"] --> app["Streamlit"]
    sql --> nb["notebooks"]
```

- **Quality gate.** Each query in `sql/tests/` returns the rows that break one rule: duplicate keys, missing ids, orphaned foreign keys, negative prices or payments, deliveries before purchase, review scores outside 1-5. The gate runs before the keys are added, so a duplicate shows up as a named failure with sample rows. Any failure rolls the whole rebuild back.
- **Views** hold the business logic once: order-grain GMV, item-grain categories in English, customer-month spend, delivery days and lateness.
- **GMV** here means item price plus freight on delivered orders, counted in the month the order was placed. Olist publishes no costs, so there is no margin.
- **On time** means delivered on or before the estimated day shown at purchase (calendar days; the estimate has no time of day). Delivered orders missing either date count in neither the numerator nor the denominator.

![Delivery tab in dark mode: monthly on-time rate and late-delivery rate by state](docs/assets/dashboard-delivery-dark.png)

More detail: [docs/architecture.md](docs/architecture.md), [docs/metric_definitions.md](docs/metric_definitions.md), [docs/runbook.md](docs/runbook.md).

## The dashboard

- **Overview**: four KPI cards for the latest complete month (change against the month before, 12-month sparkline), monthly GMV and AOV with an All time / 2017 / 2018 switch, top categories and states, and a short list of findings computed from the data.
- **Delivery**: monthly on-time rate and the ten states with the highest late-delivery rate.
- **Monthly table**: every purchase month, with a CSV download.

It starts in the light or dark theme of the viewer's system, and the theme can be switched in the app menu. Icons are Google Material Symbols, which ship with Streamlit; the font is Inter from Google Fonts, falling back to the system sans-serif offline. Theme colours live in `.streamlit/config.toml`; the background gradient and card shadow are a small CSS block in `src/ui/style.py`. The Refresh button clears the one-hour query cache.

## Running it

Needs Docker and [uv](https://docs.astral.sh/uv/); `make setup` creates a Python 3.12 environment. No local `psql`. Without uv: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt` with Python 3.11 to 3.13.

```bash
make setup                          # .venv (Python 3.12) with the requirements
.venv/bin/python scripts/get_data.py --verify   # after unzipping the Kaggle files into data/raw/olist/
make db                             # PostgreSQL 15 in Docker (compose.yaml)
make pipeline                       # tables, load, quality gate, keys, views: about 4 s
make app                            # dashboard on http://localhost:8501
```

The dataset is on Kaggle as [olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Without a Kaggle login, `make data` downloads the same eight files from a public Hugging Face copy pinned to one commit and rejects any file whose checksum differs. The checksum check is this separate step; the pipeline itself only checks that the files exist, so it also runs on other Olist-shaped CSVs such as the test fixtures.

Connection settings come from `DB_*` variables; copy `.env.example` to `.env` to change them. If port 5432 is busy, set `DB_PORT` there.

The notebooks in `analysis/notebooks/` run the same SQL and save charts to `analysis/figures/`; `analysis/reports/` holds the write-ups.

## Tests

```bash
make lint
make test
```

The unit tests cover the KPI arithmetic, the findings text and the SQL file parsing. The database tests build the schema from a five-order synthetic dataset in a throwaway database and check the dashboard numbers against a hand calculation, that a negative price fails the gate and leaves the previous load untouched, that a duplicate order is caught by the gate rather than a key error, and that a missing CSV stops the run before anything is written. CI runs all of them against PostgreSQL 15 on Python 3.11, 3.12 and 3.13.

## Limits

- A 2016-2018 snapshot. Orders placed in the final weeks were still in transit, so the last months' GMV is a lower bound; the dashboard shows the share not yet delivered.
- No costs, marketing or returns data, so no margin, CAC or net revenue.
- The saved notebook outputs and `analysis/reports/` predate two fixes to the lateness flag (orders with no delivery date no longer count as on time; same-day deliveries no longer count as late). Their delivery percentages are slightly off; rerun the notebooks for current figures.
- The geolocation file is not loaded.

## Licence

Code: MIT, see [LICENSE](LICENSE). The Olist dataset is published by Olist under CC BY-NC-SA 4.0 and is not included in this repository.
