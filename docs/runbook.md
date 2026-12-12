# Runbook

How to build the database from scratch, what each step does, and what to do when it fails.

## Prerequisites

- Docker (for PostgreSQL 15). No local `psql` is needed.
- uv (`make setup` creates a Python 3.12 `.venv`), or Python 3.11 to 3.13 with pip.
- The eight Olist CSVs in `data/raw/olist/` (see step 2).

## 1. Environment

```bash
cp .env.example .env          # optional; the defaults match compose.yaml
make setup                    # uv: .venv (Python 3.12) with requirements.txt and requirements-dev.txt
```

If port 5432 is taken on your machine, set `DB_PORT` in `.env`; compose and the Python code both read it.

## 2. Data

Download `olistbr/brazilian-ecommerce` from Kaggle and unzip it into `data/raw/olist/`, then check it:

```bash
.venv/bin/python scripts/get_data.py --verify
```

Without a Kaggle account, `make data` (`get_data.py --download`) fetches the same files from a public Hugging Face copy pinned to one commit. Files are accepted only if their SHA-256 matches the values in `scripts/get_data.py`. The geolocation file is not used.

## 3. Database

```bash
make db                       # docker compose up -d --wait
```

## 4. Pipeline

```bash
make pipeline                 # python -m src.pipeline
```

The run is one transaction:

| Step | Files |
|---|---|
| Schema and tables (drops and recreates them) | `sql/ddl/01_create_schema.sql`, `sql/ddl/02_create_tables.sql` |
| Load | `COPY ... FROM STDIN` built from the `\copy` lines in `sql/load/01_bulk_insert_data.sql` |
| Data-quality gate | every numbered query in `sql/tests/*.sql`; each returns the rows that break a rule |
| Keys, foreign keys, indexes | `sql/ddl/03_add_constraints.sql` |
| Views | `sql/views/*.sql` |

The quality gate runs before the keys are added, so a duplicate or an orphan shows up as a named failed check with sample rows rather than as a constraint error.

Exit codes: `0` built, `1` a quality check failed, `2` an input CSV is missing, `3` PostgreSQL is not reachable. On `1` the transaction is rolled back and the previous load stays as it was. On `2` nothing is written.

The load file still works with plain `psql` from the repository root (`psql -f sql/load/01_bulk_insert_data.sql`), because its paths are relative.

## 5. Dashboard and notebooks

```bash
make app                      # streamlit run src/main.py
jupyter lab analysis/notebooks
```

The saved notebook outputs predate two fixes to `is_delayed` (NULL when a date is missing; calendar-day comparison), so their delivery percentages differ slightly from a fresh run.

## Tests

```bash
make lint
make test
```

The database tests create and drop a throwaway database on the server from `.env`. They are skipped when PostgreSQL is not reachable, unless `REQUIRE_DB=1` is set (CI sets it).

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Cannot connect to PostgreSQL` | The container is not up or `DB_PORT` differs. `docker compose ps`, then check `.env`. |
| `Missing input files` | Step 2 was skipped or the files sit in a sub-folder. They must be directly in `data/raw/olist/`. |
| `FAIL (n rows)` on a check | The sample rows under the check show the offending keys. Fix or replace the source file and rerun. |
| Dashboard says the schema is empty | Run `make pipeline` against the same database the app points at. |
