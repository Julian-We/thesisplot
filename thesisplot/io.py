"""Saving figures for LaTeX (PDF) and for editing (SVG)."""

import io
import re
from pathlib import Path

import matplotlib as mpl
from matplotlib import cbook, font_manager
from matplotlib.text import Text

# Applied to every savefig in save(), so text stays editable even if the
# thesis style was reset: TrueType fonts in PDF/PS, real <text> in SVG.
EXPORT_RC = {"pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"}

_BASEFONT = re.compile(rb"/BaseFont\s*/([^\s/<>\[\]()]+)")


def embedded_fonts(fig):
    """Names of the fonts a PDF of ``fig`` would embed (subset prefix removed).

    This is what ``pdffonts`` and Illustrator show; it includes the fonts
    used by mathtext ($...$) and any fallback glyphs.
    """
    buf = io.BytesIO()
    with mpl.rc_context(EXPORT_RC):
        fig.savefig(buf, format="pdf")
    names = {m.decode("latin-1") for m in _BASEFONT.findall(buf.getvalue())}
    return sorted({n.split("+", 1)[1] if re.match(r"^[A-Z]{6}\+", n) else n
                   for n in names})


def _family(text):
    path = font_manager.findfont(text.get_fontproperties())
    return font_manager.get_font(path).family_name


def _check_fonts(fig):
    """Raise ValueError if the figure would embed any font other than Arial."""
    bad = [f for f in embedded_fonts(fig) if not f.startswith("Arial")]
    if not bad:
        return
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    wrong = [f"{t.get_text()!r} ({fam})" for t in texts
             if (fam := _family(t)) != "Arial"]
    lines = [f"The figure uses fonts other than Arial: {', '.join(bad)}."]
    if wrong:
        lines.append("Text not in Arial: " + "; ".join(wrong[:10])
                     + (" …" if len(wrong) > 10 else "") + ".")
        lines.append("The thesis style was not active when the figure was "
                     "created: call tp.use() before plt.subplots() and do not "
                     "reset the style afterwards (plt.rcdefaults(), "
                     "plt.style.use('default'), …).")
    else:
        math = [t.get_text() for t in texts if cbook.is_math_text(t.get_text())]
        lines.append("Probably from mathtext: " + "; ".join(map(repr, math[:10]))
                     + ". Use \\it, \\bf, \\mathbfit or plain text, and avoid "
                     "symbols Arial does not have.")
    lines.append("Pass check_fonts=False to tp.save() to save anyway.")
    raise ValueError("\n".join(lines))


def save(fig, name, outdir="figures", formats=("pdf", "svg"), check_fonts=True,
         **kwargs):
    """Save a figure in several formats at its exact figsize.

    PDF  -> include in LaTeX with \\includegraphics{...} (no scaling).
    SVG  -> edit in Inkscape / Illustrator; text stays editable.

    PDF/PS fonts are always embedded as TrueType (fonttype 42) and SVG text
    is always written as text (svg.fonttype "none"), whatever the current
    rcParams. With ``check_fonts=True`` (default) nothing is written if any
    text would not be in Arial; a ValueError names the text instead.

    bbox_inches="tight" is deliberately NOT used: it crops the figure and
    changes its size, so the fonts would no longer be printed at the
    sizes set in the style file. Constrained layout handles the margins.

    Returns the list of written paths.
    """
    if check_fonts:
        _check_fonts(fig)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []
    with mpl.rc_context(EXPORT_RC):
        for fmt in formats:
            path = outdir / f"{name}.{fmt}"
            fig.savefig(path, format=fmt, **kwargs)
            paths.append(path)
    return paths
