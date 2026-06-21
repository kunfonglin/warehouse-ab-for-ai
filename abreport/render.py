"""Render BigQuery A/B SQL from a validated config.

Static templates live in ../templates/*.sql with $placeholders; the parts that
vary in *count* (the metric/guardrail columns) are built here in Python and
injected as a single block, because string.Template cannot loop.
"""
from pathlib import Path
from string import Template

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


def _tpl(name):
    return Template((TEMPLATE_DIR / name).read_text(encoding="utf-8"))


def render_assignment(cfg):
    return _tpl("01_assignment.sql").substitute(
        experiment_name=cfg["experiment_name"],
        assignment_table=cfg["tables"]["assignment"],
        exposure_table=cfg["tables"]["exposure"],
        user_id_column=cfg["columns"]["user_id"],
        timestamp_column=cfg["columns"]["timestamp"],
        exposure_filter=cfg["exposure_filter"],
        start_date=cfg["start_date"],
        salt=cfg["salt"],
        control_pct=cfg["split"]["control_pct"],
    )


def _all_metrics(cfg):
    return [cfg["primary_metric"]] + cfg.get("guardrails", [])


def render_rollup(cfg):
    event_col = cfg["columns"]["event"]
    user_aggs = ",\n".join(
        f"    MAX(IF(o.{event_col} = '{m['event']}', 1, 0)) AS mu_{m['name']}"
        for m in _all_metrics(cfg)
    )
    pm = cfg["primary_metric"]
    rollups = [
        f"  SUM(mu_{pm['name']}) AS {pm['name']}_num",
        f"  SAFE_DIVIDE(SUM(mu_{pm['name']}), COUNT(*)) AS {pm['name']}_rate",
    ]
    for g in cfg.get("guardrails", []):
        rollups.append(f"  SAFE_DIVIDE(SUM(mu_{g['name']}), COUNT(*)) AS {g['name']}_rate")
    return _tpl("02_rollup.sql").substitute(
        experiment_name=cfg["experiment_name"],
        rollup_table=cfg["tables"]["rollup"],
        assignment_table=cfg["tables"]["assignment"],
        outcomes_table=cfg["tables"]["outcomes"],
        outcomes_user_id_column=cfg["columns"]["outcomes_user_id"],
        metric_user_aggregates=user_aggs,
        metric_variant_rollups=",\n".join(rollups),
    )


def render_significance(cfg):
    pm = cfg["primary_metric"]
    gsel, gstats, gchk = "", "", ""
    for g in cfg.get("guardrails", []):
        name = g["name"]
        gsel += (f",\n    MAX(IF(variant='control',   {name}_rate, NULL)) AS {name}_c"
                 f",\n    MAX(IF(variant='treatment', {name}_rate, NULL)) AS {name}_t")
        # per-guardrail z, so a breach needs a *significant* adverse move, not noise
        gstats += (f",\n    SAFE_DIVIDE({name}_t - {name}_c, "
                   f"SQRT( (({name}_c*(1-{name}_c))/n_c) + (({name}_t*(1-{name}_t))/n_t) )) AS {name}_z")
        # must_not_increase -> breach when treatment significantly HIGHER (z > 1.96)
        # must_not_decrease -> breach when treatment significantly LOWER  (z < -1.96)
        cond = f"{name}_z > 1.96" if g.get("direction", "must_not_increase") == "must_not_increase" \
            else f"{name}_z < -1.96"
        gchk += f",\n  ({cond}) AS {name}_breached"
    return _tpl("03_significance.sql").substitute(
        experiment_name=cfg["experiment_name"],
        primary_rate=f"{pm['name']}_rate",
        rollup_table=cfg["tables"]["rollup"],
        guardrail_select=gsel,
        guardrail_stats=gstats,
        guardrail_checks=gchk,
    )


def render_all(cfg):
    return {
        "01_assignment.sql": render_assignment(cfg),
        "02_rollup.sql": render_rollup(cfg),
        "03_significance.sql": render_significance(cfg),
    }
