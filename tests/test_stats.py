"""The ported statistics must give the same results as the original utils.py."""

import numpy as np
import pytest
from scipy import stats as st

from thesisplot.stats import (get_stars, holm, paired_analysis,
                              statistical_analysis)


def original(a, b):  # copy of utils.py
    normal = min(st.normaltest(a).pvalue > 0.05, st.normaltest(b).pvalue > 0.05)
    if normal:
        t, p = st.ttest_ind(a, b)
        return "t-test", t, p
    t, p = st.mannwhitneyu(a, b)
    return "Mann-Whitney U test", t, p


rng = np.random.default_rng(42)
CASES = [
    (rng.normal(70, 8, 12), rng.normal(92, 4, 12)),     # normal -> t-test
    (rng.exponential(1, 30), rng.exponential(2, 30)),  # skewed -> MWU
    (rng.normal(0, 1, 5), rng.normal(1, 1, 6)),        # n < 8 -> MWU
]


@pytest.mark.parametrize("a,b", CASES)
def test_same_as_original(a, b):
    test, stat, p = statistical_analysis(a, b)
    o_test, o_stat, o_p = original(a, b)
    assert test == o_test
    assert stat == pytest.approx(o_stat)
    assert p == pytest.approx(o_p)


def test_small_n_note():
    res = statistical_analysis(*CASES[2])
    assert res.test == "Mann-Whitney U test"
    assert len(res.notes) == 2


@pytest.mark.parametrize("p,s", [(0.0005, "***"), (0.005, "**"),
                                 (0.03, "*"), (0.05, "ns"), (0.2, "ns")])
def test_stars(p, s):
    assert get_stars(p) == s


# --- paired tests: same decision logic, applied to the differences --------

def _paired_cases():
    r = np.random.default_rng(42)
    b = r.normal(10, 2, 12)
    normal = (b, b + r.normal(1, 0.5, 12))          # differences: normaltest p = 0.65
    b = r.exponential(1, 30)
    skewed = (b, b + r.exponential(1, 30))          # differences: normaltest p < 0.001
    small = (r.normal(0, 1, 6), r.normal(1, 1, 6))  # n = 6 < 8
    return [(*normal, "paired t-test"),
            (*skewed, "Wilcoxon signed-rank test"),
            (*small, "Wilcoxon signed-rank test")]


PAIRED_CASES = _paired_cases()


@pytest.mark.parametrize("a,b,expected", PAIRED_CASES)
def test_paired_matches_scipy(a, b, expected):
    res = paired_analysis(a, b)
    if len(a) >= 8:  # the case really is on the intended side of alpha
        assert (st.normaltest(a - b).pvalue > 0.05) == (expected == "paired t-test")
    assert res.test == expected
    assert res.n1 == res.n2 == len(a)
    assert res.normality_p1 == pytest.approx(st.normaltest(a - b).pvalue,
                                             nan_ok=True)
    direct = st.ttest_rel(a, b) if expected == "paired t-test" else st.wilcoxon(a, b)
    assert res.statistic == pytest.approx(direct.statistic)
    assert res.pvalue == pytest.approx(direct.pvalue)


def test_paired_drops_missing_and_notes_small_n():
    a = np.array([1.0, 2.0, np.nan, 4.0, 5.0])
    b = np.array([1.5, 2.5, 3.0, np.nan, 6.0])
    res = paired_analysis(a, b)
    assert res.n1 == 3
    assert any("missing" in n for n in res.notes)
    assert any("n = 3 < 8" in n for n in res.notes)


def test_paired_length_mismatch():
    with pytest.raises(ValueError):
        paired_analysis([1, 2, 3], [1, 2])


@pytest.mark.parametrize("p,expected", [
    ([0.01, 0.04, 0.03], [0.03, 0.06, 0.06]),   # 3*0.01, 2*0.03, max(1*0.04, 0.06)
    ([0.5, 0.001], [0.5, 0.002]),               # 2*0.001, max(1*0.5, 0.002)
    ([0.6, 0.7], [1.0, 1.0]),                   # 2*0.6 capped at 1
    ([0.02], [0.02]),                           # one test: unchanged
])
def test_holm(p, expected):
    assert holm(p) == pytest.approx(expected)
