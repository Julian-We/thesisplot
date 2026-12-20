"""Fonts: every saved figure uses Arial, SVG text stays text, tp.save refuses otherwise."""

import re

import matplotlib

matplotlib.use("Agg")
import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402
from matplotlib import font_manager  # noqa: E402

import thesisplot as tp  # noqa: E402
from thesisplot.io import embedded_fonts  # noqa: E402

try:
    font_manager.findfont("Arial", fallback_to_default=False)
except ValueError:
    pytest.skip("Arial is not installed", allow_module_level=True)

MATH_LABEL = r"$\it{tdrd7a}$ ($\mu$m)"


@pytest.fixture(autouse=True)
def _restore_rc():
    with mpl.rc_context():
        yield
    plt.close("all")


def _figure(ylabel="Intensity"):
    fig, ax = plt.subplots(figsize=(tp.cm(4), tp.cm(4)))
    ax.plot([0, 1], [0, 1])
    ax.set_title("Title")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel(ylabel)
    return fig


def _svg_families(text):
    return re.findall(r"font-family: ([^;\"]*)", text)


def test_style_figure_with_mathtext_is_all_arial(tmp_path):
    tp.use()
    fig = _figure(MATH_LABEL)
    pdf, svg = tp.save(fig, "f", outdir=tmp_path)

    assert embedded_fonts(fig)
    assert all(f.startswith("Arial") for f in embedded_fonts(fig))
    assert "Arial-ItalicMT" in embedded_fonts(fig)
    assert pdf.exists()

    text = svg.read_text()
    assert text.count("<text") >= 4
    fams = _svg_families(text)
    assert fams and all(f.strip().startswith("'Arial'") for f in fams)
    assert "DejaVu Sans'\"" not in text and "'DejaVu Sans'>" not in text


def test_figure_without_style_raises_and_writes_nothing(tmp_path):
    tp.use()
    plt.rcdefaults()
    fig = _figure()
    with pytest.raises(ValueError, match="tp.use()"):
        tp.save(fig, "f", outdir=tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_mathtext_in_non_arial_math_font_raises(tmp_path):
    tp.use()
    mpl.rcParams["mathtext.fontset"] = "dejavusans"
    fig = _figure(MATH_LABEL)
    with pytest.raises(ValueError, match="mathtext"):
        tp.save(fig, "f", outdir=tmp_path)


def test_svg_text_stays_text_even_if_fonttype_was_reset(tmp_path):
    tp.use()
    mpl.rcParams["svg.fonttype"] = "path"
    mpl.rcParams["pdf.fonttype"] = 3
    fig = _figure()
    _, svg = tp.save(fig, "f", outdir=tmp_path)
    assert svg.read_text().count("<text") >= 4
    assert mpl.rcParams["svg.fonttype"] == "path"  # caller's settings untouched


def test_check_fonts_false_saves_anyway(tmp_path):
    tp.use()
    plt.rcdefaults()
    fig = _figure()
    paths = tp.save(fig, "f", outdir=tmp_path, check_fonts=False)
    assert all(p.exists() for p in paths)
    # still editable text, even without the style
    assert paths[1].read_text().count("<text") >= 4
