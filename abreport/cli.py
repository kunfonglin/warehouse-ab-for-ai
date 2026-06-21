"""abreport CLI: `render` a config to SQL, or `demo` the pipeline on synthetic data."""
import argparse
import random
from pathlib import Path

from . import render, stats
from .config import load_config


def cmd_render(args):
    cfg = load_config(args.config)
    out = render.render_all(cfg)
    if args.out:
        d = Path(args.out)
        d.mkdir(parents=True, exist_ok=True)
        for name, sql in out.items():
            (d / name).write_text(sql, encoding="utf-8")
        print(f"wrote {len(out)} SQL files to {d}/")
    else:
        for name, sql in out.items():
            print(f"-- ========== {name} ==========")
            print(sql)
    return 0


# Synthetic demo: known-true effects so you can watch the verdict logic fire.
# - 'completion'  : a REAL win (30% -> 36%)            -> primary significant
# - 'safety_flag' : NO real change (5% both)           -> guardrail ignores noise
# - 'retention_7d': a REAL drop (50% -> 45%)           -> guardrail BREACHED
# So the decision is DO NOT SHIP even though the primary metric "won" — exactly the
# trap step 03 exists to catch. The guardrail uses a significance test, so the flat
# safety_flag does NOT trip it on noise.
_DEMO_RATES = {
    "control":   {"completion": 0.30, "safety_flag": 0.05, "retention_7d": 0.50},
    "treatment": {"completion": 0.36, "safety_flag": 0.05, "retention_7d": 0.45},
}
_DEMO_GUARDRAILS = [("safety_flag", "must_not_increase"),
                    ("retention_7d", "must_not_decrease")]


def cmd_demo(args):
    rng = random.Random(args.seed)
    metrics = ["completion", "safety_flag", "retention_7d"]
    counts = {"control": 0, "treatment": 0}
    succ = {v: {m: 0 for m in metrics} for v in counts}
    for i in range(args.n):
        v = "control" if i % 2 == 0 else "treatment"
        counts[v] += 1
        for m in metrics:
            if rng.random() < _DEMO_RATES[v][m]:
                succ[v][m] += 1

    prim = stats.two_proportion(counts["control"], succ["control"]["completion"],
                                counts["treatment"], succ["treatment"]["completion"])

    L = [f"=== abreport DEMO (synthetic data, seed={args.seed}, n={args.n}) ===", ""]
    L.append("Rollup (per variant):")
    L.append("  %-10s %8s %12s %12s %13s" %
             ("variant", "n_users", "completion", "safety_flag", "retention_7d"))
    for v in ("control", "treatment"):
        L.append("  %-10s %8d %11.1f%% %11.1f%% %12.1f%%" % (
            v, counts[v],
            100 * succ[v]["completion"] / counts[v],
            100 * succ[v]["safety_flag"] / counts[v],
            100 * succ[v]["retention_7d"] / counts[v]))
    L += ["", "Primary metric: completion"]
    L.append("  control=%.3f  treatment=%.3f  lift=%+.3f" % (prim["p_c"], prim["p_t"], prim["lift"]))
    L.append("  z=%.2f  p=%.4f  95%% CI for lift=[%+.3f, %+.3f]" %
             (prim["z"], prim["p_value"], prim["ci95_low"], prim["ci95_high"]))
    L.append("  verdict(95%%): %s" % ("SIGNIFICANT" if prim["significant_95"] else "not significant"))
    L += ["", "Guardrails (breach = statistically significant adverse move, not noise):"]
    breaches = []
    for name, direction in _DEMO_GUARDRAILS:
        g = stats.two_proportion(counts["control"], succ["control"][name],
                                 counts["treatment"], succ["treatment"][name])
        if direction == "must_not_increase":
            breached = g["z"] > 1.96     # treatment significantly higher
        else:
            breached = g["z"] < -1.96    # treatment significantly lower
        if breached:
            breaches.append(name)
        L.append("  %-13s %-18s control=%.3f treatment=%.3f  z=%+.2f -> %s" %
                 (name, direction, g["p_c"], g["p_t"], g["z"], "BREACHED" if breached else "ok"))

    if prim["significant_95"] and prim["lift"] > 0 and not breaches:
        decision = "SHIP — significant win, no guardrail breached."
    elif prim["significant_95"] and prim["lift"] > 0:
        decision = "DO NOT SHIP — significant win BUT guardrail breached: " + ", ".join(breaches)
    elif not prim["significant_95"]:
        decision = "DO NOT SHIP — primary lift not statistically significant (could be noise)."
    else:
        decision = "DO NOT SHIP — no positive significant lift."
    L += ["", "DECISION: " + decision]
    print("\n".join(L))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="abreport",
        description="config-driven warehouse A/B significance reports")
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("render", help="render BigQuery SQL from a JSON config")
    pr.add_argument("config", help="path to the experiment config JSON")
    pr.add_argument("--out", help="write .sql files into this dir (default: print to stdout)")
    pr.set_defaults(func=cmd_render)

    pd = sub.add_parser("demo", help="run the whole pipeline on synthetic data")
    pd.add_argument("--n", type=int, default=8000, help="number of synthetic users")
    pd.add_argument("--seed", type=int, default=7, help="RNG seed (reproducible)")
    pd.set_defaults(func=cmd_demo)

    args = p.parse_args(argv)
    return args.func(args)
