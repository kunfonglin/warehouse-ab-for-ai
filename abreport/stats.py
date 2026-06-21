"""Two-proportion significance test (stdlib only).

This is the same math step 03's SQL computes, kept in Python so the demo and
tests can verify it without a warehouse. Aggregating across many users is what
turns noisy per-event signal into a reliable verdict (the TensorZero point).
"""
import math


def _norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def two_proportion(n_c, x_c, n_t, x_t):
    """Two-proportion z-test, control vs treatment.

    n_c/n_t = group sizes; x_c/x_t = success counts.
    Returns rates, absolute lift, standard error, z, two-sided p-value,
    a 95% CI for the lift, and whether it clears the 95% bar.
    """
    if n_c <= 0 or n_t <= 0:
        raise ValueError("group sizes must be > 0")
    p_c = x_c / n_c
    p_t = x_t / n_t
    lift = p_t - p_c
    se = math.sqrt(p_c * (1.0 - p_c) / n_c + p_t * (1.0 - p_t) / n_t)
    z = lift / se if se > 0 else 0.0
    return {
        "p_c": p_c,
        "p_t": p_t,
        "lift": lift,
        "se": se,
        "z": z,
        "significant_95": abs(z) > 1.96,
        "ci95_low": lift - 1.96 * se,
        "ci95_high": lift + 1.96 * se,
        "p_value": 2.0 * (1.0 - _norm_cdf(abs(z))),
    }
