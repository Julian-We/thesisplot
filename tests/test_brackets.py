"""add_brackets must report exactly what the shared statistics give."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

import thesisplot as tp  # noqa: E402

# groups "A", "B", "C" are not in the colour scheme -> all accent (expected)
pytestmark = pytest.mark.filterwarnings("ignore:.*colour scheme")


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close(fig)


def _groups():
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "g": ["A"] * 12 + ["B"] * 12 + ["C"] * 12,
        "v": np.r_[rng.normal(0, 1, 12), rng.normal(0.3, 1, 12),
                   rng.normal(3, 1, 12)],
    })


def test_independent_matches_stats_and_holm(ax):
    df = _groups()
    comps = [("A", "B"), ("B", "C"), ("A", "C")]
    tp.strip_mean_sd(df, "g", "v", ax=ax)
    res = tp.add_brackets(ax, df, "g", "v", comps)
    raw = [tp.statistical_analysis(df.v[df.g == a], df.v[df.g == b]) for a, b in comps]
    assert list(res.test) == [r.test for r in raw]
    assert res.p.to_numpy() == pytest.approx([r.pvalue for r in raw])
    assert res.p_adj.to_numpy() == pytest.approx(tp.holm([r.pvalue for r in raw]))
    assert list(res.stars) == [tp.get_stars(p) for p in res.p_adj]


def test_ns_not_drawn_by_default(ax):
    df = _groups()
    tp.strip_mean_sd(df, "g", "v", ax=ax)
    res = tp.add_brackets(ax, df, "g", "v", [("A", "B"), ("A", "C")])
    assert res.stars[0] == "ns" and not res.drawn[0]
    assert res.drawn[1]
    assert [t.get_text() for t in ax.texts] == [res.stars[1]]


def test_paired_uses_complete_pairs(ax):
    rng = np.random.default_rng(1)
    base = rng.normal(10, 2, 9)
    df = pd.DataFrame({"id": np.tile(np.arange(9), 2),
                       "g": ["pre"] * 9 + ["post"] * 9,
                       "v": np.r_[base, base + rng.normal(1, 0.5, 9)]})
    df = df.drop(index=17)  # replicate 8 has no "post" value
    res = tp.add_brackets(ax, df, "g", "v", [("pre", "post")], pair="id")
    wide = df.pivot(index="id", columns="g", values="v").dropna()
    direct = tp.paired_analysis(wide["pre"], wide["post"])
    assert res.n1[0] == 8
    assert res.test[0] == direct.test
    assert res.p[0] == pytest.approx(direct.pvalue)
    assert res.p_adj[0] == pytest.approx(direct.pvalue)  # one comparison


def test_unknown_group(ax):
    with pytest.raises(ValueError):
        tp.add_brackets(ax, _groups(), "g", "v", [("A", "Z")])
