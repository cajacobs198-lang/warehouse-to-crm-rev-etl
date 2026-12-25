# Incremental sync from the warehouse to the CRM

An account upgrades from $4,500 to $5,000 a month without logging in. A sync based on the last login would miss the change. The [customer health model](models/customer_health.yaml) uses `updated_at` to select rows and save progress. It sends `last_login_at` to the CRM only as a customer attribute.

This offline prototype uses in-memory warehouse and CRM adapters with SQLite for sync state. The warehouse simulates the timestamp filter without executing SQL. No live connectors are included.

## Quick start

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python -m revetl.cli run --model models/customer_health.yaml
python -m revetl.cli run --model models/customer_health.yaml
```

With fresh state the first run writes three accounts and the second writes zero. The [sync tests](tests/test_sync.py) then change only billing and the update time for one account. Only that account is sent, with its original login date.

## Checkpoint behavior

- Each run accepts timestamps strictly later than the last successful cutoff. Offset timestamps are compared in UTC. Timestamps without an offset are treated as UTC.
- A missing or invalid update time stops the run before any CRM write. An incomplete write leaves the checkpoint unchanged. A retry may repeat upserts already accepted by a destination.
- On upgrade, an older demo checkpoint whose saved schema lacks `updated_at` triggers one full refresh. Use a new model name if switching between two existing timestamp fields.
- The example assumes a complete snapshot and an advancing update time. A production source with late arrivals or arrivals tied at the previous cutoff needs a replay window and deduplication or a source change log.

See the [build-or-buy decision](docs/ADR-001-build-vs-buy-reverse-etl.md) for the tradeoffs behind this example.

## Layout

```
src/revetl/
  models.py            YAML model parsing + validation
  adapters/
    warehouse_mock.py  In-memory warehouse used by tests and the demo
    crm_mock.py        In-memory CRM that records writes
  drift.py             Compare current schema to last-sync schema
  incremental.py       UTC cutoff comparisons and checkpoint calculation
  sync.py              Read, check schema, select changes, write and save progress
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
