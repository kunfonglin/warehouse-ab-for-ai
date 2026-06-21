# warehouse-ab-for-ai

**A/B test your AI features where your data already lives — in the warehouse, with SQL. No Statsig, no Eppo, no event-data export to a third-party black box.**

You shipped an LLM feature (a new prompt, a RAG change, a model swap, an agent). Offline eval said it was better. But offline scores don't tell you whether **retention, conversion, or task-completion actually moved** — and the platforms that measure that (Statsig / Eppo) cost a small team thousands a year.

This repo is the cheap path: three SQL skeletons that run an honest online A/B for an AI feature **inside BigQuery / Snowflake / DuckDB** — the warehouse you already pay for.

> Why trust online over offline? GrowthBook's [practical guide (2026-06)](https://www.growthbook.io/blog/how-to-a-b-test-ai-a-practical-guide) documents a real Intercom case where the variant with the *lower* offline score produced the *better* business result. And TensorZero [showed (2026-05)](https://www.tensorzero.com/blog/even-very-noisy-llm-evaluators-are-useful-for-improving-ai-agents/) that single LLM-judge scores are noisy but become reliable once you **aggregate across many samples** — which is exactly what a warehouse is for.

## The method (6 steps)

1. **Define** one primary metric + guardrails up front (e.g. "new prompt should raise completion rate, but must not drop a safety floor or 7-day retention").
2. **Assign** users to A/B deterministically by hashing a stable id — one row per user, recorded once.
3. **Accumulate** enough sample (compute the size you need *before* peeking; no early stopping).
4. **Roll up** the primary metric + every guardrail per variant, in the warehouse.
5. **Test significance** with a two-proportion test; read the confidence interval, not just the point estimate.
6. **Decide** — ship only if it wins *and* no guardrail breached. Trust the online result over the offline score.

## What's in here

| File | What it does |
|---|---|
| `sql/01_assignment.sql` | Deterministic user-level A/B split (hash-based, sticky) |
| `sql/02_metric_rollup.sql` | Per-variant rollup of primary metric + guardrails |
| `sql/03_significance.sql` | Two-proportion z-test + 95% CI + guardrail check |

These are the **free skeletons** — the method, runnable. The dialect shown is BigQuery; adapt the hash/stats functions for Snowflake/DuckDB.

## Want the full setup pack?

A paid pack (dbt models + a power/sample-size notebook + a worked end-to-end example + adaptation guide for Snowflake/DuckDB) is coming: **[reserve / get notified →](PLACEHOLDER_GUMROAD_OR_VGEDU_LINK)**

---

*Built by a data engineer who measures AI features in a warehouse for a living. Issues/PRs welcome.*
