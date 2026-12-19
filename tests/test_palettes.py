"""Colour scheme: loading (gist / stored copy), name matching, accent default."""

import json
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402

import thesisplot as tp  # noqa: E402
from thesisplot import palettes  # noqa: E402

STORED = json.loads(palettes._stored_text())
GIST_TEXT = '{\n  "accent": "#112233",\n  "control": "#445566",\n}'  # trailing comma


# --- loading ---------------------------------------------------------------

def test_tests_run_offline_with_stored_copy():
    assert palettes.SCHEME_SOURCE == "stored"
    assert palettes.SCHEME == STORED


def test_trailing_comma_is_tolerated():
    assert palettes._parse_scheme(GIST_TEXT) == {"accent": "#112233",
                                                 "control": "#445566"}


@pytest.mark.parametrize("text", [
    '{"control": "#888888"}',               # no accent
    '{"accent": "#9C3D1E", "x": "nocolour"}',
    '["#9C3D1E"]',
    "not json",
])
def test_invalid_scheme_rejected(text):
    with pytest.raises(ValueError):
        palettes._parse_scheme(text)


def test_gist_used_when_reachable(monkeypatch):
    monkeypatch.delenv("THESISPLOT_OFFLINE")
    monkeypatch.setattr(palettes, "_fetch_gist", lambda: GIST_TEXT)
    scheme, source = palettes._load_scheme()
    assert source == "gist" and scheme["accent"] == "#112233"


@pytest.mark.parametrize("fetch", ["error", "invalid"])
def test_stored_copy_when_gist_fails(monkeypatch, fetch):
    def fail():
        raise OSError("no network")
    monkeypatch.delenv("THESISPLOT_OFFLINE")
    monkeypatch.setattr(palettes, "_fetch_gist",
                        fail if fetch == "error" else lambda: '{"x": 1}')
    scheme, source = palettes._load_scheme()
    assert source == "stored" and scheme == STORED


def test_offline_env_skips_fetch(monkeypatch):
    def must_not_run():
        raise AssertionError("fetched although THESISPLOT_OFFLINE=1")
    monkeypatch.setattr(palettes, "_fetch_gist", must_not_run)
    assert palettes._load_scheme()[1] == "stored"


# --- matching and defaults --------------------------------------------------

@pytest.mark.parametrize("name", ["control", "Control", "CONTROL", "ctrl", "Ctrl"])
def test_control_names(name):
    assert tp.color_for(name) == STORED["control"]


@pytest.mark.parametrize("name", ["tdrd7aKD", "Tdrd7a KD", "tdrd7a-kd", "TDRD7A_KD"])
def test_tdrd7a_names(name):
    assert tp.color_for(name) == STORED["tdrd7aKD"]


def test_unlisted_and_accent():
    assert tp.color_for("Nanos3") is None
    assert tp.color_for("accent") == tp.ACCENT == STORED["accent"]
    assert tp.palette_for(["Control", "Nanos3"]) == {
        "Control": STORED["control"], "Nanos3": STORED["accent"]}


def test_warning_when_two_conditions_fall_back_to_accent():
    with pytest.warns(UserWarning, match="accent"):
        tp.palette_for(["Nanos3", "Dnd1"])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        tp.palette_for(["Control", "Nanos3"])  # only one -> no warning


def test_single_series_is_accent():
    df = pd.DataFrame({"x": [0, 1, 2, 3], "y": [1.0, 2, 3, 5]})
    fig, ax = plt.subplots()
    tp.scatter_reg(df, "x", "y", ax)
    assert np.allclose(ax.collections[0].get_facecolor()[0][:3], to_rgb(tp.ACCENT))
    plt.close(fig)


# --- stacked_bar colours ----------------------------------------------------

def _bar_colors(ax):
    return [tuple(round(v, 6) for v in p.get_facecolor()[:3]) for p in ax.patches]


def _rounded(cols):
    return [tuple(round(v, 6) for v in to_rgb(c)) for c in cols]


def test_stacked_bar_default_shades():
    df = pd.DataFrame({"g": ["Control"] * 3 + ["Nanos3"] * 3,
                       "c": ["a", "b", "c"] * 2})
    fig, ax = plt.subplots()
    tp.stacked_bar(df, "g", "c", ax, show_n=False, legend=False)
    assert _bar_colors(ax) == (_rounded(tp.shades(STORED["control"], 3))
                               + _rounded(tp.shades(STORED["accent"], 3)))
    plt.close(fig)


def test_stacked_bar_distinct_is_okabe_ito():
    df = pd.DataFrame({"g": ["Control"] * 3, "c": ["a", "b", "c"]})
    fig, ax = plt.subplots()
    tp.stacked_bar(df, "g", "c", ax, colors="distinct", show_n=False,
                   legend=False)
    assert _bar_colors(ax) == _rounded(palettes.DEFAULT_CYCLE[:3])
    plt.close(fig)
