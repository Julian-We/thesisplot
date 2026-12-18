"""Saving figures for LaTeX (PDF) and for editing (SVG)."""

from pathlib import Path


def save(fig, name, outdir="figures", formats=("pdf", "svg"), **kwargs):
    """Save a figure in several formats at its exact figsize.

    PDF  -> include in LaTeX with \\includegraphics{...} (no scaling).
    SVG  -> edit in Inkscape / Illustrator; text stays editable.

    bbox_inches="tight" is deliberately NOT used: it crops the figure and
    changes its size, so the fonts would no longer be printed at the
    sizes set in the style file. Constrained layout handles the margins.

    Returns the list of written paths.
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []
    for fmt in formats:
        path = outdir / f"{name}.{fmt}"
        fig.savefig(path, format=fmt, **kwargs)
        paths.append(path)
    return paths
