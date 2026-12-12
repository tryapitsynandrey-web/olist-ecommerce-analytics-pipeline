# Skills and where they show up

Personal project on public data. Each row points at the file and function or query where the skill is used, and at the course it relates to.

| Skill | Where | Why it matters | Related course |
|---|---|---|---|
| Relational modelling: keys, foreign keys, indexes | `sql/ddl/02_create_tables.sql`, `sql/ddl/03_add_constraints.sql` | Eight tables joined reliably at order, item and customer grain | Microsoft SQL Server; Microsoft Power BI Data Analyst (data modelling) |
| Data-quality checks written as SQL | `sql/tests/*.sql`, `src/pipeline/quality.py` `run_checks` | A bad load is stopped and explained before anyone reads a number | Google Advanced Data Analytics; IBM Data Science |
| Transactional load with rollback | `src/pipeline/run.py` `run_pipeline`, `src/pipeline/loader.py` `load_tables` | A failed rebuild leaves yesterday's data intact | Microsoft SQL Server |
| Window functions and cohorts | `sql/analysis/02_cohorts_and_retention.sql`, `sql/views/03_vw_customer_monthly_metrics.sql` | Retention and running customer value per cohort | Microsoft SQL Server; Oxford Saïd Advanced Business Analytics with AI |
| Metric definition and correction | `sql/views/04_vw_delivery_sla_metrics.sql` `is_delayed`, `docs/metric_definitions.md` | Found two errors in the on-time metric (undated orders, same-day deliveries) and fixed them with tests | Google Advanced Data Analytics |
| Dashboard with computed KPIs | `src/core/metrics.py` `kpi_snapshot`, `src/ui/dashboard.py` | Latest-month KPIs, trends and findings read from the database, not typed in | Microsoft Power BI Data Analyst |
| Exploratory analysis in notebooks | `analysis/notebooks/*.ipynb`, `analysis/utils/sql_loader.py` | Same SQL reused for charts and write-ups | IBM Data Science; Google Advanced Data Analytics |
| Tests against a real database | `tests/test_pipeline_db.py` | Hand-calculated expected values on a synthetic dataset | Google Advanced Data Analytics |

Not shown here: predictive models, Power BI files, DAX or T-SQL. The SQL is PostgreSQL.
