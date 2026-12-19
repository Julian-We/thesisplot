"""thesisplot – consistent figure style for the thesis.

Usage:
    import thesisplot as tp
    tp.use()                       # apply the style
    fig, ax = plt.subplots(figsize=tp.figsize(0.3, 2.2))
"""

import warnings

import matplotlib.pyplot as plt
from matplotlib import font_manager

from . import palettes, plots, sizes, stats
from .io import save
from .stats import get_stars, holm, paired_analysis, statistical_analysis
from .palettes import (ACCENT, CONDITION_COLORS, OKABE_ITO, SCHEME_SOURCE,
                       color_for, lighten, palette_for, shades)
from .plots import (add_brackets, dist_strip, heatmap, line_mean_sd, paired_lines,
                    rotate_xticklabels, scatter_reg, stacked_bar,
                    strip_mean_sd)
from .sizes import FULL, HALF, QUARTER, THIRD, cm, figsize

__version__ = "1.0.0"


def use():
    """Apply the thesis style (call once, before creating figures)."""
    plt.style.use("thesisplot.thesis")
    try:
        font_manager.findfont("Arial", fallback_to_default=False)
    except ValueError:
        warnings.warn(
            "Arial is not installed on this computer; figures will use a "
            "fallback font. Install Arial before making final figures.",
            stacklevel=2,
        )


__all__ = [
    "use", "save", "figsize", "cm", "FULL", "HALF", "THIRD", "QUARTER",
    "strip_mean_sd", "dist_strip", "paired_lines", "line_mean_sd", "heatmap",
    "scatter_reg", "stacked_bar", "shades", "add_brackets",
    "rotate_xticklabels", "palette_for",
    "lighten",
    "CONDITION_COLORS", "OKABE_ITO", "ACCENT", "SCHEME_SOURCE", "color_for", "palettes", "plots", "sizes",
    "stats", "statistical_analysis", "paired_analysis", "holm", "get_stars",
]
