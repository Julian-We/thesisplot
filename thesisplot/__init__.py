"""thesisplot – consistent figure style for the thesis.

Usage:
    import thesisplot as tp
    tp.use()                       # apply the style
    fig, ax = plt.subplots(figsize=tp.figsize(0.3, 2.2))
"""

import warnings

import matplotlib.pyplot as plt
from matplotlib import font_manager

from . import palettes, plots, sizes
from .io import save
from .palettes import CONDITION_COLORS, OKABE_ITO, palette_for
from .plots import rotate_xticklabels, strip_mean_sd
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
    "strip_mean_sd", "rotate_xticklabels", "palette_for",
    "CONDITION_COLORS", "OKABE_ITO", "palettes", "plots", "sizes",
]
