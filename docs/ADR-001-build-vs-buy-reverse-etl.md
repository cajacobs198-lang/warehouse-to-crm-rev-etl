# ADR-001: Build vs buy for warehouse-to-CRM activation

**Status:** Accepted
**Date:** 2026-04-22
**Author:** Chaim Jacobs (solo project)

## Context

We need to push warehouse-derived account attributes (`health_score`, `last_login_at`, `mrr_usd`, etc.) into HubSpot as custom properties. Current state: a manually-run SQL-to-CSV-to-HubSpot-import pipeline that breaks every other week and is owned by no one. Vendors in this category (Hightouch, Census, Polytomic) cost $30k–$80k per year for our row volume. We're a 50-person company with one revenue engineer.

## Decision

Build a small reverse-ETL framework in-house, rooted in YAML model files. Defer buying for at least 12 months or until we cross either of two thresholds: (a) more than 20 active syncs, or (b) sync logic that requires UI-driven authoring by non-engineers.

## Options Considered

### Option A: Buy Hightouch / Census now

| Dimension | Assessment |
|---|---|
| Time to first sync | 1–2 days |
| Annual cost | $30k–$80k |
| Engineering toil | Near zero ongoing |
| Lock-in | High (config in vendor UI) |
| Audit / replay | Vendor-dependent |

**Pros:** Fastest path. Mature. Comes with observability and error UIs.
**Cons:** Cost is a real budget hit at our stage. Sync configs live in vendor UI; migration cost grows over time. Custom transformations require their DSL.

### Option B: Build minimal framework (this repo)

| Dimension | Assessment |
|---|---|
| Time to first sync | ~1 week |
| Annual cost | Engineering time only |
| Engineering toil | Low if scope stays small |
| Lock-in | None; YAML + Python |
| Audit / replay | Owned by us (Postgres state table) |

**Pros:** All sync logic is text-in-git. No vendor cost. Trivial to extend with custom transformations because they're just Python. Postgres state table makes replay one SQL query.
**Cons:** We own observability, retries, schema drift, rate limiting. Not free even at small scale.

### Option C: Cron + custom Python per sync

| Dimension | Assessment |
|---|---|
| Time to first sync | Hours |
| Engineering toil | Compounds |
| Audit / replay | DIY per script |
| Maintainability | Decays |

**Pros:** Trivial to start.
**Cons:** This is what we already have. We're here because it doesn't scale to even five syncs without becoming the team's least-loved cron job.

## Trade-off Analysis

B beats C because the marginal cost of the second, third, and fourth sync is much lower with a framework than with one-off scripts. B beats A because at our row volume the vendor's per-row pricing is 10–20x what the engineering investment costs amortized over a year. The break-even is roughly when (a) we want a non-engineer to author syncs in a UI, or (b) we cross enough syncs that ownership of the framework becomes someone's full job.

The risk is scope creep. If "build" turns into reverse-engineering Hightouch, we lose. The mitigation is the explicit triggers in the Decision section.

## Consequences

- We own retries, drift detection, and rate limiting. The repo includes them but they need to be exercised in prod.
- Extending to a new CRM means writing a thin adapter, not a vendor onboarding.
- Migration to Hightouch/Census later is straightforward: every sync is a YAML file, easy to translate to vendor config.
- Visible to leadership: we deliberately chose not to spend $40k. Document the cost we *did* incur (engineering days) for honest comparison later.

## Action Items

1. Land the framework with the customer_health sync (this PR).
2. Add observability: log every sync's row count, drift status, and duration to our metrics pipeline.
3. Schedule a re-evaluation in Q4 against the two thresholds above.
