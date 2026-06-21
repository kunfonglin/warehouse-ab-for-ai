"""Load + validate an abreport experiment config (JSON)."""
import json
from pathlib import Path


class ConfigError(ValueError):
    pass


_REQUIRED_TOP = ["experiment_name", "start_date", "tables", "columns", "primary_metric"]
_REQUIRED_TABLES = ["assignment", "rollup", "exposure", "outcomes"]
_REQUIRED_COLUMNS = ["user_id", "timestamp", "outcomes_user_id", "event"]
_VALID_DIRECTIONS = ("must_not_increase", "must_not_decrease")


def load_config(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate(data)


def validate(cfg):
    for k in _REQUIRED_TOP:
        if k not in cfg:
            raise ConfigError(f"missing required key: {k}")
    for k in _REQUIRED_TABLES:
        if k not in cfg["tables"]:
            raise ConfigError(f"missing tables.{k}")
    for k in _REQUIRED_COLUMNS:
        if k not in cfg["columns"]:
            raise ConfigError(f"missing columns.{k}")
    pm = cfg["primary_metric"]
    if "name" not in pm or "event" not in pm:
        raise ConfigError("primary_metric needs both 'name' and 'event'")
    for g in cfg.get("guardrails", []):
        if "name" not in g or "event" not in g:
            raise ConfigError("each guardrail needs both 'name' and 'event'")
        d = g.get("direction", "must_not_increase")
        if d not in _VALID_DIRECTIONS:
            raise ConfigError(f"guardrail '{g['name']}' has bad direction {d!r} "
                              f"(expected one of {_VALID_DIRECTIONS})")
    # defaults
    cfg.setdefault("salt", cfg["experiment_name"])
    cfg.setdefault("exposure_filter", "TRUE")
    cfg.setdefault("split", {})
    cfg["split"].setdefault("control_pct", 50)
    return cfg
