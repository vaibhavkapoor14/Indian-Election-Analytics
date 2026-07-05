# Architecture

```mermaid
flowchart LR
    A[Raw CSVs\nstates / constituencies / parties /\nelections / candidates / turnout] --> B[pandas ETL\netl_pipeline.py]
    B --> C[Curated CSVs\nresults_master, party_seat_tally,\nstate_summary, turnout_trends, ...]
    A --> D[MySQL\nload_mysql.py + schema.sql]
    D --> E[(indian_elections DB)]
    E -->|SQL queries| F[analytical_queries.sql]
    C --> G[Excel Workbook\nbuild_excel_dashboard.py]
    C --> H[Power BI]
    C --> I[Tableau]
    E -.live connection.-> H
    E -.live connection.-> I
```

## Component responsibilities

| Component | Tech | Responsibility |
|---|---|---|
| `generate_dataset.py` | Python | Synthetic dataset generation (states, constituencies, parties, candidates, turnout) |
| `etl_pipeline.py` | Python + pandas | Joins/aggregates raw tables into analysis-ready curated CSVs |
| `schema.sql` | MySQL DDL | Normalized relational schema with FKs and indexes |
| `load_mysql.py` | Python + SQLAlchemy | Applies schema and bulk-loads raw CSVs into MySQL |
| `analytical_queries.sql` | SQL | Joins, window functions, and aggregations for reporting |
| `build_excel_dashboard.py` | Python + openpyxl | Formula-driven Excel workbook with charts |
| Power BI | BI tool | Interactive dashboards, either from curated CSVs or live MySQL |
| Tableau | BI tool | Interactive dashboards/maps, either from curated CSVs or live MySQL |

## Why both a curated-CSV path and a MySQL path?

The curated CSVs (`data/curated/`) let you open the Excel workbook or wire up
Power BI/Tableau immediately with zero infrastructure. The MySQL path
(`sql/schema.sql` + `load_mysql.py`) demonstrates the relational-database
skills (normalization, foreign keys, SQL joins/window functions) that a data
analytics role also expects, and is what you'd actually point a scheduled
Power BI/Tableau refresh at in a real deployment.

## Suggested orchestration (for a production version)

```
generate_dataset.py ──► etl_pipeline.py ──► build_excel_dashboard.py
                    └──► load_mysql.py ──► (Power BI / Tableau scheduled refresh)
```

Wire this up with cron, Airflow, or a simple Makefile for a fully automated
nightly refresh.
