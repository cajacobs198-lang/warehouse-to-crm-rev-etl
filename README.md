# warehouse-to-crm-rev-etl

A small reverse-ETL framework: define a sync from a warehouse query to a CRM custom object in YAML, run it on a cron, and get incremental updates with deduplication, schema drift detection, and per-row retries. The goal is not to replace Hightouch or Census; it's to give a GTM engineer enough primitives to ship a sync in a day without buying a vendor.

> **Status:** the sync engine (YAML models, incremental diff, drift detection, sync state) is implemented and tested against mock warehouse and CRM adapters. Real Snowflake, BigQuery, Postgres, HubSpot and Salesforce adapters are not written yet; the YAML examples below show the intended configuration.

## The GTM problem this solves

Most mid-market teams have one of three states for warehouse-to-CRM activation:

1. They pay $30k+/year for a vendor for two syncs.
2. They have a brittle scheduled SQL query that loads CSVs into HubSpot.
3. They want to do it but the rev-ops engineer is busy.

This project is the third state, productized into the second one made durable. You write a `models/*.yaml`, set warehouse + CRM credentials, and `python -m revetl run` does the rest.

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env  # set warehouse + CRM creds, or USE_MOCK=true for offline
python -m revetl.cli run --model models/customer_health.yaml
```

A model file looks like:

```yaml
# models/customer_health.yaml
name: customer_health
source:
  warehouse: snowflake          # snowflake | bigquery | postgres
  query: |
    select account_id as id,
           health_score, last_login_at, mrr_usd
    from analytics.customer_health
    where updated_at > coalesce({{ since }}, '1970-01-01')
incremental_field: updated_at
primary_key: id
destination:
  crm: hubspot                  # hubspot | salesforce
  object: companies
  field_map:
    health_score: custom_health_score
    last_login_at: last_login_date
    mrr_usd: mrr
batch_size: 100
on_drift: warn                  # warn | fail
```

## Architecture

```mermaid
flowchart LR
    A[YAML model] --> B[Loader]
    B --> C[Warehouse adapter<br/>snowflake / bigquery / pg]
    C --> D[Diff vs last sync<br/>incremental_field]
    D --> E[Schema drift check]
    E --> F[CRM adapter<br/>hubspot / salesforce]
    F --> G[(Sync state<br/>Postgres)]
    G --> H[Audit + metrics]
```

## Design choices

See `docs/ADR-001-build-vs-buy-reverse-etl.md` for the full discussion. Highlights:

- **YAML-first.** The unit of work is a model file. Code paths exist for adapters and not for sync logic.
- **Adapters are thin.** Each warehouse and CRM adapter implements one `read()` or `write()` method. Adding Redshift or Pipedrive is ~50 lines.
- **Drift detection is loud, not silent.** When a column appears or disappears in the source query, the engine logs it and either warns or fails per the model's `on_drift` setting. Surprises kill trust.
- **Sync state in your own Postgres.** No state in third-party SaaS so you can rerun, replay, or migrate without coordinating with a vendor.

## Layout

```
src/revetl/
  models.py            YAML model parsing + validation
  adapters/
    warehouse_mock.py  In-memory warehouse used by tests and the demo
    crm_mock.py        In-memory CRM that records writes
  drift.py             Compare current schema to last-sync schema
  sync.py              Orchestration: read → diff → drift → write
  state.py             SQLAlchemy-backed last_sync state (Postgres or SQLite)
  cli.py
models/
  customer_health.yaml Sample
docs/
  ADR-001-build-vs-buy-reverse-etl.md
```

## Roadmap

1. Postgres warehouse adapter and HubSpot CRM adapter (a HubSpot developer test account is free).
2. Snowflake and BigQuery adapters.
3. Salesforce adapter via the Bulk API.

MIT.
