import json
from pathlib import Path

from abreport import render
from abreport.config import validate

_ROOT = Path(__file__).resolve().parent.parent


def _cfg():
    return validate(json.loads((_ROOT / "config.example.json").read_text(encoding="utf-8")))


def test_no_leftover_placeholders():
    for name, sql in render.render_all(_cfg()).items():
        assert "$" not in sql, f"unsubstituted placeholder left in {name}"


def test_tables_and_metric_present():
    out = render.render_all(_cfg())
    assert "analytics.ab_assignment_ai_prompt_v1" in out["01_assignment.sql"]
    assert "completion_rate" in out["02_rollup.sql"]
    assert "completion_rate" in out["03_significance.sql"]


def test_guardrails_rendered_with_direction():
    out = render.render_all(_cfg())
    sig = out["03_significance.sql"]
    # breach requires a *significant* adverse move (z threshold), not a raw point diff
    assert "safety_flag_z" in sig
    assert "(safety_flag_z > 1.96) AS safety_flag_breached" in sig
    assert "(retention_7d_z < -1.96) AS retention_7d_breached" in sig


def test_control_pct_threshold_in_assignment():
    out = render.render_all(_cfg())
    assert "< 50," in out["01_assignment.sql"]  # default control_pct=50
