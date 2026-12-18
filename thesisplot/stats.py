"""Two-group statistics shared by all experiments.

Ported from utils.py. The decision logic is unchanged:

1. Test each group for normality with D'Agostino-Pearson
   (scipy.stats.normaltest), alpha = 0.05.
2. Both groups normal  -> independent two-sample t-test
   (scipy.stats.ttest_ind, equal variances assumed = Student's t-test).
   Otherwise           -> Mann-Whitney U test (two-sided).

Additions compared with utils.py (results are identical):
- the normality p-values and group sizes are returned, so the methods
  section and figure legends can report them;
- a note is returned when a group is too small for normaltest
  (n < 8: scipy returns NaN, and the group is then treated as
  "not normal", which selects the Mann-Whitney U test).
"""

from dataclasses import dataclass, field

import numpy as np
from scipy import stats as _st

NORMALTEST_MIN_N = 8  # below this, scipy.stats.normaltest returns NaN


@dataclass
class TestResult:
    test: str                 # "t-test" or "Mann-Whitney U test"
    statistic: float          # t (t-test) or U (Mann-Whitney)
    pvalue: float
    n1: int
    n2: int
    normality_p1: float
    normality_p2: float
    notes: list = field(default_factory=list)

    @property
    def stars(self):
        return get_stars(self.pvalue)

    def __iter__(self):
        # allows: test_type, statistic, p_value = statistical_analysis(...)
        return iter((self.test, self.statistic, self.pvalue))


def _clean(x):
    x = np.asarray(x, dtype=float)
    return x[~np.isnan(x)]


def is_normal(data, alpha=0.05):
    """D'Agostino-Pearson normality test. Returns (is_normal, p-value).

    For n < 8 the p-value is NaN and the result is False.
    """
    p = _st.normaltest(_clean(data)).pvalue
    return bool(p > alpha), float(p)


def parametric(data_set1, data_set2, alpha=0.05):
    """True if both data sets pass the normality test (as in utils.py)."""
    return is_normal(data_set1, alpha)[0] and is_normal(data_set2, alpha)[0]


def statistical_analysis(data_set1, data_set2, alpha=0.05):
    """Compare two independent groups; see the module docstring.

    Returns a TestResult. It can be unpacked like the old function:
        test_type, statistic, p_value = statistical_analysis(a, b)
    """
    a, b = _clean(data_set1), _clean(data_set2)
    norm1, p1 = is_normal(a, alpha)
    norm2, p2 = is_normal(b, alpha)

    notes = []
    for name, x in (("group 1", a), ("group 2", b)):
        if len(x) < NORMALTEST_MIN_N:
            notes.append(
                f"{name}: n = {len(x)} < {NORMALTEST_MIN_N}, normality could "
                "not be tested; treated as not normal."
            )

    if norm1 and norm2:
        res = _st.ttest_ind(a, b)
        test = "t-test"
    else:
        res = _st.mannwhitneyu(a, b, alternative="two-sided")
        test = "Mann-Whitney U test"

    return TestResult(test, float(res.statistic), float(res.pvalue),
                      len(a), len(b), p1, p2, notes)


def paired_analysis(data_set1, data_set2, alpha=0.05):
    """Compare two paired / matched groups (same replicate at the same index).

    Same idea as statistical_analysis, applied to the paired differences:
    1. D'Agostino-Pearson normality test on data_set1 - data_set2,
       alpha = 0.05 (n < 8: cannot be tested, treated as not normal).
    2. Normal -> paired t-test (scipy.stats.ttest_rel);
       otherwise -> Wilcoxon signed-rank test (scipy.stats.wilcoxon,
       two-sided, scipy defaults: pairs with difference 0 are dropped).

    Pairs with a missing value in either group are dropped (see notes).
    Returns a TestResult with n1 = n2 = number of pairs, normality_p1 = the
    normality p-value of the differences and normality_p2 = NaN.
    """
    a = np.asarray(data_set1, dtype=float)
    b = np.asarray(data_set2, dtype=float)
    if a.shape != b.shape:
        raise ValueError("Paired data sets must have the same length.")
    keep = ~(np.isnan(a) | np.isnan(b))
    notes = []
    if (~keep).any():
        notes.append(f"{int((~keep).sum())} pair(s) with a missing value "
                     "dropped.")
    a, b = a[keep], b[keep]
    diff = a - b

    norm, p_norm = is_normal(diff, alpha)
    if len(diff) < NORMALTEST_MIN_N:
        notes.append(
            f"differences: n = {len(diff)} < {NORMALTEST_MIN_N}, normality "
            "could not be tested; treated as not normal."
        )

    if norm:
        res = _st.ttest_rel(a, b)
        test = "paired t-test"
    else:
        zeros = int(np.sum(diff == 0))
        if zeros:
            notes.append(f"{zeros} pair(s) with difference 0 dropped by the "
                         "Wilcoxon test.")
        res = _st.wilcoxon(a, b, alternative="two-sided")
        test = "Wilcoxon signed-rank test"

    return TestResult(test, float(res.statistic), float(res.pvalue),
                      len(a), len(b), p_norm, float("nan"), notes)


def holm(pvalues):
    """Holm-Bonferroni adjusted p-values, in the input order.

    Sort ascending; the i-th smallest (i = 0, 1, …) is multiplied by
    (m - i), capped at 1, and made non-decreasing.
    """
    p = np.asarray(pvalues, dtype=float)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(np.argsort(p, kind="stable")):
        running = max(running, min(1.0, (m - rank) * p[idx]))
        adj[idx] = running
    return adj


def get_stars(p_value):
    """*** p < 0.001, ** p < 0.01, * p < 0.05, otherwise "ns"."""
    if p_value < 0.001:
        return "***"
    elif p_value < 0.01:
        return "**"
    elif p_value < 0.05:
        return "*"
    else:
        return "ns"
