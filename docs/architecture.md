# Architecture

SQL does the modelling and the checks; Python only moves files into PostgreSQL, runs the checks and draws the results.

```mermaid
flowchart LR
    csv["data/raw/olist/*.csv<br/>(8 files; get_data.py checks SHA-256)"] --> load
    subgraph tx["python -m src.pipeline (one transaction)"]
        ddl["sql/ddl 01-02<br/>schema + tables"] --> load["COPY from sql/load"]
        load --> dq["sql/tests<br/>quality gate"]
        dq -->|all pass| keys["sql/ddl 03<br/>keys + indexes"]
        keys --> views["sql/views<br/>order, item, customer-month, SLA"]
    end
    dq -->|any fail| rb["rollback, exit 1"]
    views --> analysis["sql/analysis/*.sql"]
    analysis --> nb["Jupyter notebooks<br/>+ markdown reports"]
    analysis --> app["Streamlit dashboard<br/>src/main.py"]
```

## Layers

| Folder | Role |
|---|---|
| `sql/ddl/` | Schema `olist`, eight tables with native types, then primary keys, foreign keys and indexes. |
| `sql/load/` | One `\copy` line per table with relative paths. The Python loader turns each into `COPY ... FROM STDIN`; plain `psql` can run the same file. |
| `sql/tests/` | Numbered queries that return the rows breaking a rule (duplicates, missing keys, orphans, negative values, impossible dates, review scores outside 1-5). |
| `sql/views/` | `vw_order_fact` (order grain, GMV), `vw_item_fact` (item grain, English category), `vw_customer_monthly_metrics` (customer-month spend and running LTV), `vw_delivery_sla_metrics` (delivery days and lateness). |
| `sql/analysis/` | One file per question: revenue and AOV, cohorts, delivery SLA, review drivers, payment types, dashboard inputs. |
| `src/pipeline/` | Loader, quality gate and the command-line runner. |
| `src/core/`, `src/ui/` | Dashboard data access, KPI arithmetic (`metrics.py`, no Streamlit imports) and Streamlit components. |
| `analysis/` | Notebooks, their helper package and the markdown reports written from them. |

## Decisions

- **Quality gate before constraints.** Adding keys first would turn a duplicate order into a constraint error that names one row. Running the checks first reports every broken rule with sample rows, then the keys are added on data already known to satisfy them.
- **One transaction for the rebuild.** `02_create_tables.sql` drops the tables. Inside a transaction a failed gate or a crash rolls back to the previous load instead of leaving an empty schema.
- **Strict parsing of the load file.** The loader accepts only `\copy table(columns) FROM 'path' WITH (...)` lines and fails on anything else, so the file cannot drift into something the loader silently skips.
- **Views, not materialised tables.** About 100k orders; the slowest analysis query took 0.28 s against PostgreSQL in Docker on an Apple-silicon Mac, so there is nothing to cache yet.
- **No orchestrator.** Five ordered steps fit in one short runner (`src/pipeline/run.py`). Airflow or dbt would add more setup than they remove at this size.

## Known limits

- The data is a 2016-2018 snapshot. Orders placed in the last weeks were still in transit, so delivered GMV for those months is understated and their on-time rate covers only the orders that had arrived; the dashboard shows the not-delivered share.
- Notebook outputs and `analysis/reports/` were saved before two fixes to `is_delayed` (NULL when a date is missing; calendar-day comparison) and were not re-executed.
- The geolocation file is not loaded.
