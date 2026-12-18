"""Reusable plot types with consistent line widths and marker sizes."""

import numpy as np
import pandas as pd
import seaborn as sns

from .palettes import palette_for


def _order(data, x, order):
    if order is not None:
        return list(order)
    col = data[x]
    if isinstance(col.dtype, pd.CategoricalDtype):
        return list(col.cat.categories)
    return list(pd.unique(col.dropna()))


def strip_mean_sd(
    data,
    x,
    y,
    ax,
    order=None,
    palette=None,
    point_size=3,
    alpha=0.6,
    jitter=0.15,
    bar_width=0.5,
    seed=0,
):
    """Individual data points with mean ± SD per group.

    The horizontal bar is the mean, the error bar is ± 1 standard
    deviation (sample SD, ddof=1). Groups with one value get no error bar.

    Returns a DataFrame with n, mean and SD per group, useful for the
    figure legend or the text.
    """
    order = _order(data, x, order)
    if palette is None:
        palette = palette_for(order)

    # seaborn draws jitter from numpy's global generator: seed it so the
    # figure looks identical every time, then restore the previous state.
    state = np.random.get_state()
    np.random.seed(seed)
    try:
        sns.stripplot(
            data=data,
            x=x,
            y=y,
            hue=x,
            order=order,
            hue_order=order,
            palette=palette,
            size=point_size,
            alpha=alpha,
            jitter=jitter,
            linewidth=0,
            legend=False,
            ax=ax,
            zorder=1,
        )
    finally:
        np.random.set_state(state)

    stats = (
        data.groupby(x, observed=True)[y]
        .agg(n="count", mean="mean", sd="std")
        .reindex(order)
    )

    for i, (_, row) in enumerate(stats.iterrows()):
        # mean bar
        ax.hlines(row["mean"], i - bar_width / 2, i + bar_width / 2,
                  color="black", linewidth=1.2, zorder=5)
        # ± SD
        if row["n"] > 1:
            ax.errorbar(i, row["mean"], yerr=row["sd"], fmt="none",
                        ecolor="black", elinewidth=0.6, capsize=2,
                        capthick=0.6, zorder=5)

    ax.set_xlim(-0.5, len(order) - 0.5)
    return stats


def rotate_xticklabels(ax, rotation=45):
    """Rotate x tick labels so their ends line up with the ticks."""
    for label in ax.get_xticklabels():
        label.set_rotation(rotation)
        label.set_horizontalalignment("right")
        label.set_rotation_mode("anchor")
