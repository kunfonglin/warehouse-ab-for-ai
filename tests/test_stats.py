from abreport.stats import two_proportion


def test_significant_win():
    r = two_proportion(1000, 100, 1000, 140)  # 10% vs 14%
    assert abs(r["lift"] - 0.04) < 1e-9
    assert r["z"] > 1.96
    assert r["significant_95"] is True


def test_not_significant():
    r = two_proportion(500, 100, 500, 105)  # 20% vs 21%
    assert r["significant_95"] is False


def test_ci_brackets_lift():
    r = two_proportion(1000, 100, 1000, 140)
    assert r["ci95_low"] < r["lift"] < r["ci95_high"]


def test_no_diff_is_zero_lift():
    r = two_proportion(800, 80, 800, 80)
    assert abs(r["lift"]) < 1e-12
    assert r["significant_95"] is False
