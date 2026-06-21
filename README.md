# warehouse-ab-for-ai

**A/B test your AI features where your data already lives — in the warehouse, with SQL. No Statsig, no Eppo, no event-data export to a third-party black box.**

You shipped an LLM feature (a new prompt, a RAG change, a model swap, an agent). Offline eval said it was better. But offline scores don't tell you whether **retention, conversion, or task-completion actually moved** — and the platforms that measure that (Statsig / Eppo) cost a small team thousands a year.

This repo gives you the cheap path: point a small config at your own tables and it renders the BigQuery SQL for an honest online A/B — **assignment → metric rollup → two-proportion significance + guardrails**.

> Why trust online over offline? GrowthBook's [practical guide (2026-06)](https://www.growthbook.io/blog/how-to-a-b-test-ai-a-practical-guide) documents a real Intercom case where the variant with the *lower* offline score produced the *better* business result. And TensorZero [showed (2026-05)](https://www.tensorzero.com/blog/even-very-noisy-llm-evaluators-are-useful-for-improving-ai-agents/) that single LLM-judge scores are noisy but become reliable once you **aggregate across many samples** — which is exactly what a warehouse is for.

## The method (6 steps)

1. **Define** one primary metric + guardrails up front (e.g. "new prompt should raise completion, but must not drop a safety floor or 7-day retention").
2. **Assign** users to A/B deterministically by hashing a stable id — one row per user, recorded once.
3. **Accumulate** enough sample (compute the size you need *before* peeking; no early stopping).
4. **Roll up** the primary metric + every guardrail per variant, in the warehouse.
5. **Test significance** with a two-proportion test; read the confidence interval, not just the point estimate.
6. **Decide** — ship only if it wins *and* no guardrail is breached. Trust the online result over the offline score.

## Quickstart

**See it run on synthetic data (no warehouse needed):**

```bash
python3 -m abreport demo
```

This builds a synthetic experiment with a known-true effect and runs the whole pipeline. It's rigged so the primary metric *wins* but a guardrail (retention) *significantly drops* — so the verdict is **DO NOT SHIP** even though the headline metric looks good. That's the exact trap this tool exists to catch:

```
Primary metric: completion
  control=0.300  treatment=0.360  lift=+0.060   z=5.72   verdict(95%): SIGNIFICANT
Guardrails (breach = statistically significant adverse move, not noise):
  safety_flag   must_not_increase  ... z=+1.21 -> ok          # noise, correctly ignored
  retention_7d  must_not_decrease  ... z=-2.48 -> BREACHED
DECISION: DO NOT SHIP — significant win BUT guardrail breached: retention_7d
```

**Generate the SQL for your own data:** copy `config.example.json`, point it at your tables/columns/metrics, and render:

```bash
python3 -m abreport render my_config.json            # print SQL to stdout
python3 -m abreport render my_config.json --out sql/ # or write 3 .sql files
```

Then run the three generated statements in your BigQuery console, in order. The tool never needs your warehouse credentials — it only generates SQL you run yourself.

## The config (what you fill in)

```json
{
  "experiment_name": "ai_prompt_v1",
  "tables":  { "assignment": "...", "rollup": "...", "exposure": "analytics.events", "outcomes": "analytics.events" },
  "columns": { "user_id": "user_id", "timestamp": "event_ts", "outcomes_user_id": "user_id", "event": "event" },
  "exposure_filter": "feature = 'ai_prompt'",
  "primary_metric": { "name": "completion", "event": "task_completed" },
  "guardrails": [
    { "name": "safety_flag",  "event": "safety_flag", "direction": "must_not_increase" },
    { "name": "retention_7d", "event": "returned_7d", "direction": "must_not_decrease" }
  ]
}
```

Metrics are modelled as "did this user fire event X at least once" (a per-user proportion). Guardrails carry a `direction`; a breach requires a **statistically significant** adverse move (z beyond ±1.96), so a flat metric won't trip on noise.

## What's in here

| Path | What it does |
|---|---|
| `abreport/` | the engine: `config` (load/validate) · `render` (config → BigQuery SQL) · `stats` (two-proportion test) · `cli` (`render` / `demo`) |
| `templates/` | the 3 parameterized SQL templates |
| `config.example.json` | copy this, point it at your tables |
| `tests/` | unit tests for the stats and the SQL rendering |

## Honest limitations

- **You need random assignment.** A real online A/B requires users to be split into variants *when the feature ships* (an exposure log with a variant, or a sticky hash split you control). If you can't randomize, you're doing a weaker before/after comparison — interpret with care.
- **BigQuery dialect.** The hash (`FARM_FINGERPRINT`) and `SAFE_DIVIDE` are BigQuery; adapt for Snowflake/DuckDB.
- **Proportion metrics only** for now (rates like completion/retention). Continuous metrics (revenue, latency) would need a t-test variant — not included yet.

## Want the full setup pack?

A paid pack (dbt models + a power/sample-size notebook + continuous-metric tests + a worked end-to-end example) is in the works: **[reserve / get notified →](PLACEHOLDER_GUMROAD_OR_VGEDU_LINK)**

---

*Built by a data engineer who measures AI features in a warehouse for a living. Issues/PRs welcome.*
