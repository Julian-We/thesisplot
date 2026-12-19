"""Reusable plot types with consistent line widths and marker sizes."""

import matplotlib as mpl
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import cbook
from matplotlib.collections import LineCollection
from scipy import stats as _st

from .palettes import (DEFAULT_CYCLE, DIVERGING, SEQUENTIAL, lighten,
                       palette_for, shades)
from .stats import get_stars, holm, paired_analysis, statistical_analysis


def _order(data, x, order):
    if order is not None:
        return list(order)
    col = data[x]
    if isinstance(col.dtype, pd.CategoricalDtype):
        return list(col.cat.categories)
    return list(pd.unique(col.dropna()))


def _strip(data, x, y, ax, order, palette, point_size, alpha, jitter, seed,
           zorder, rasterized=False):
    """Jittered points, one colour per group, reproducible jitter."""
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
            zorder=zorder,
            rasterized=rasterized,
        )
    finally:
        np.random.set_state(state)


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

    _strip(data, x, y, ax, order, palette, point_size, alpha, jitter, seed,
           zorder=1)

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


def dist_strip(
    data,
    x,
    y,
    ax,
    order=None,
    palette=None,
    kind="box",
    width=None,
    point_size=1.5,
    alpha=0.4,
    jitter=0.2,
    rasterize_points=False,
    seed=0,
):
    """Box or violin plot per group with all data points overlaid.

    For groups with many points. Summary shown is the median and IQR
    (not mean ± SD):

    kind="box"    : box from Q1 to Q3, line at the median, whiskers to the
                    most extreme point within 1.5 × IQR of the box (Tukey).
                    No separate outlier markers – every point is drawn.
    kind="violin" : kernel density (Scott's bandwidth), cut at the data
                    range, all violins the same maximum width; inside,
                    seaborn's inner="quart": dotted lines at Q1 and Q3,
                    dashed line at the median, each spanning the violin.

    Quartiles use linear interpolation (numpy/matplotlib default).
    width defaults to 0.6 (box) or 0.8 (violin).

    Returns a DataFrame per group with n, mean, sd (ddof=1), median, q1,
    q3 and, for kind="box", whisker_low and whisker_high.
    """
    if kind not in ("box", "violin"):
        raise ValueError(f'kind must be "box" or "violin", not {kind!r}')
    order = _order(data, x, order)
    if palette is None:
        palette = palette_for(order)
    if width is None:
        width = 0.6 if kind == "box" else 0.8
    light = {k: lighten(c, 0.5) for k, c in palette.items()}
    lw = mpl.rcParams["axes.linewidth"]
    common = dict(data=data, x=x, y=y, hue=x, order=order, hue_order=order,
                  palette=light, saturation=1, width=width, linecolor="black",
                  linewidth=lw, legend=False, ax=ax)

    grouped = data.groupby(x, observed=True)[y]
    stats = grouped.agg(
        n="count",
        mean="mean",
        sd="std",
        median="median",
        q1=lambda v: v.quantile(0.25),
        q3=lambda v: v.quantile(0.75),
    ).reindex(order)

    if kind == "box":
        sns.boxplot(whis=1.5, showfliers=False, zorder=1, **common)
        # whisker ends exactly as matplotlib draws them
        whisk = {g: cbook.boxplot_stats(v.dropna().to_numpy(), whis=1.5)[0]
                 for g, v in grouped}
        stats["whisker_low"] = [whisk[g]["whislo"] if g in whisk else np.nan
                                for g in order]
        stats["whisker_high"] = [whisk[g]["whishi"] if g in whisk else np.nan
                                 for g in order]
    else:
        sns.violinplot(inner="quart", cut=0, bw_method="scott",
                       density_norm="width", zorder=1, **common)

    _strip(data, x, y, ax, order, palette, point_size, alpha, jitter, seed,
           zorder=2, rasterized=rasterize_points)

    ax.set_xlim(-0.5, len(order) - 0.5)
    return stats


def paired_lines(
    data,
    x,
    y,
    ax,
    pair,
    order=None,
    palette=None,
    point_size=3,
    alpha=0.4,
    line_color="0.6",
    line_width=0.5,
    show_mean_sd=True,
    bar_width=0.3,
):
    """Paired / matched samples: one thin line per replicate.

    data  : tidy DataFrame with one row per replicate and condition.
    pair  : column identifying the replicate (e.g. embryo, experiment);
            each (pair, x) combination may occur only once.

    Points sit exactly at the condition positions (no jitter). Lines join a
    replicate's values in neighbouring conditions (in `order`). A replicate
    missing a condition keeps its points but has no line to or from that
    condition.

    show_mean_sd draws mean ± SD (sample SD, ddof=1) of all points of a
    condition on top of its points (black bar `bar_width` wide + error bar).

    Returns a DataFrame per condition with n, mean, sd and n_pairs (number of
    replicates with a value in every condition – the n of a paired test).
    """
    order = _order(data, x, order)
    if palette is None:
        palette = palette_for(order)

    d = data.loc[data[x].isin(order) & data[y].notna(), [pair, x, y]]
    dup = d.duplicated([pair, x], keep=False)
    if dup.any():
        bad = d.loc[dup, [pair, x]].drop_duplicates().to_numpy().tolist()
        raise ValueError(
            f"More than one value per replicate and condition ({pair}, {x}): "
            f"{[tuple(b) for b in bad[:5]]}. Average technical replicates "
            "first."
        )
    wide = d.pivot(index=pair, columns=x, values=y).reindex(columns=order)
    pos = {c: i for i, c in enumerate(order)}

    # replicate lines between neighbouring conditions
    segments = []
    for _, row in wide.iterrows():
        for a, b in zip(order[:-1], order[1:]):
            if pd.notna(row[a]) and pd.notna(row[b]):
                segments.append([(pos[a], row[a]), (pos[b], row[b])])
    ax.add_collection(LineCollection(segments, colors=line_color,
                                     linewidths=line_width, zorder=1))

    # points
    for c in order:
        v = d.loc[d[x] == c, y].to_numpy()
        ax.scatter(np.full(len(v), pos[c]), v, s=point_size ** 2,
                   color=palette[c], alpha=alpha, linewidths=0, zorder=2)

    stats = (
        d.groupby(x, observed=True)[y]
        .agg(n="count", mean="mean", sd="std")
        .reindex(order)
    )
    stats["n_pairs"] = int(wide.notna().all(axis=1).sum())

    if show_mean_sd:
        for i, (_, row) in enumerate(stats.iterrows()):
            if not row["n"] > 0:
                continue
            ax.hlines(row["mean"], i - bar_width / 2, i + bar_width / 2,
                      color="black", linewidth=1.2, zorder=5)
            if row["n"] > 1:
                ax.errorbar(i, row["mean"], yerr=row["sd"], fmt="none",
                            ecolor="black", elinewidth=0.6, capsize=2,
                            capthick=0.6, zorder=5)

    ax.set_xticks(range(len(order)), [str(c) for c in order])
    ax.set_xlim(-0.5, len(order) - 0.5)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.autoscale_view(scalex=False)
    return stats


def line_mean_sd(
    data,
    x,
    y,
    ax,
    hue=None,
    order=None,
    palette=None,
    unit=None,
    point_size=2,
    point_alpha=0.4,
    band_alpha=0.25,
    legend=True,
):
    """Time course / dose response: mean line, shaded ± SD band, all points.

    x     : numeric column (time, dose). Means are taken per exact x value;
            bin nearly-equal values first.
    hue   : column with the conditions (one line each); None = one series.
            `order` and `palette` refer to the hue levels.
    unit  : optional column identifying repeated measurements of the same
            replicate (e.g. embryo); its points are joined by thin lines in
            the condition colour. Each (hue, unit, x) may occur only once.

    The band is mean ± SD (sample SD, ddof=1). Where an x value has only one
    point the SD is undefined and the band has a gap. For a log dose axis,
    call ax.set_xscale("log") afterwards (dose 0 cannot be shown).

    Returns a DataFrame with n, mean, sd per (hue level, x).
    """
    d = data.dropna(subset=[x, y])
    if hue is None:
        d = d.assign(_series=y)
        hue_col, levels = "_series", [y]
    else:
        hue_col, levels = hue, _order(d, hue, order)
        d = d[d[hue].isin(levels)]
    if palette is None:
        palette = palette_for(levels)

    if unit is not None:
        dup = d.duplicated([hue_col, unit, x], keep=False)
        if dup.any():
            bad = d.loc[dup, [unit, x]].drop_duplicates().to_numpy().tolist()
            raise ValueError(
                f"More than one value per {unit} and {x}: "
                f"{[tuple(b) for b in bad[:5]]}. Average technical replicates "
                "first."
            )

    stats = (
        d.groupby([hue_col, x], observed=True)[y]
        .agg(n="count", mean="mean", sd="std")
    )
    lw_line = mpl.rcParams["lines.linewidth"]

    for level in levels:
        color = palette[level]
        sub = d[d[hue_col] == level]
        if sub.empty:
            continue
        s = stats.loc[level].sort_index()
        xs = s.index.to_numpy(dtype=float)

        ax.fill_between(xs, s["mean"] - s["sd"], s["mean"] + s["sd"],
                        color=color, alpha=band_alpha, linewidth=0, zorder=1)
        if unit is not None:
            segs = [g.sort_values(x)[[x, y]].to_numpy(dtype=float)
                    for _, g in sub.groupby(unit, observed=True) if len(g) > 1]
            ax.add_collection(LineCollection(segs, colors=[color],
                                             linewidths=0.5,
                                             alpha=point_alpha, zorder=1.5))
        ax.scatter(sub[x], sub[y], s=point_size ** 2, color=color,
                   alpha=point_alpha, linewidths=0, zorder=2)
        ax.plot(xs, s["mean"], color=color, linewidth=lw_line, zorder=3,
                label=str(level))

    if hue is not None and legend:
        ax.legend()
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.autoscale_view()

    if hue is None:
        stats = stats.droplevel(0)
    else:
        stats = stats.rename_axis([hue, x])
    return stats


def heatmap(
    data,
    ax,
    center=None,
    vmin=None,
    vmax=None,
    cmap=None,
    cbar=True,
    cbar_label=None,
    annot=False,
    fmt=".2f",
    row_order=None,
    col_order=None,
    square=False,
    rasterized=False,
):
    """Heatmap of a matrix (wide DataFrame: index -> rows, columns -> columns).

    center=None : sequential colormap (palettes.SEQUENTIAL, viridis), limits
                  from the data unless vmin/vmax are given.
    center=c    : diverging colormap (palettes.DIVERGING, vlag) centred at c;
                  limits symmetric, c ± the largest distance from c, unless
                  vmin/vmax are given (e.g. vmin=-1, vmax=1 for correlations).
    cmap        : overrides the automatic choice.

    No visible borders between cells; every row and column is labelled
    (row labels horizontal); missing
    values are left empty (transparent in the saved file). annot=True writes
    the values (format `fmt`) into the cells. rasterized=True draws the cells
    as an image to keep PDFs of large matrices small.

    Returns the matrix as drawn (after row_order / col_order) with
    .attrs = {"vmin", "vmax", "center", "cmap"}.
    """
    m = pd.DataFrame(data)
    if row_order is not None:
        m = m.loc[list(row_order)]
    if col_order is not None:
        m = m[list(col_order)]

    values = m.to_numpy(dtype=float)
    if center is None:
        cmap = SEQUENTIAL if cmap is None else cmap
        vmin = np.nanmin(values) if vmin is None else vmin
        vmax = np.nanmax(values) if vmax is None else vmax
    else:
        cmap = DIVERGING if cmap is None else cmap
        if vmin is None or vmax is None:
            span = np.nanmax(np.abs(values - center))
            vmin = center - span if vmin is None else vmin
            vmax = center + span if vmax is None else vmax

    sns.heatmap(
        m,
        ax=ax,
        vmin=vmin,
        vmax=vmax,
        center=center,
        cmap=cmap,
        cbar=cbar,
        cbar_kws={} if cbar_label is None else {"label": cbar_label},
        annot=annot,
        fmt=fmt,
        linewidths=0,
        square=square,
        xticklabels=True,
        yticklabels=True,
        rasterized=rasterized,
    )
    # A hairline edge in each cell's own colour closes the thin light seams
    # PDF viewers / Illustrator show between neighbouring cells.
    mesh = ax.collections[0]
    mesh.set_edgecolor("face")
    mesh.set_linewidth(0.1)
    # seaborn turns row labels vertical when it predicts overlap; keep them
    # horizontal for a consistent look.
    ax.tick_params(axis="y", labelrotation=0)

    out = m.copy()
    out.attrs = {"vmin": float(vmin), "vmax": float(vmax), "center": center,
                 "cmap": cmap}
    return out


def scatter_reg(
    data,
    x,
    y,
    ax,
    hue=None,
    order=None,
    palette=None,
    fit=False,
    ci=95,
    identity_line=False,
    point_size=3,
    alpha=0.6,
    rasterize_points=False,
    legend=True,
):
    """Scatter of two continuous variables, optional regression line.

    hue           : optional column with conditions (own colour, own fit);
                    `order` and `palette` refer to its levels.
    fit=True      : ordinary least-squares line (scipy.stats.linregress) per
                    condition, drawn over the range of its x values only.
    ci            : confidence level (%) of the shaded band around the fitted
                    line, from the t distribution (exact, no bootstrap);
                    None = no band.
    identity_line : dashed y = x line (e.g. replicate vs replicate).

    Returns a DataFrame per condition with n, pearson_r, pearson_p,
    spearman_rho, spearman_p (always, NaN for n < 3) and, with fit=True,
    slope, intercept and r2. pearson_p is also the p-value of the slope.
    """
    d = data.dropna(subset=[x, y])
    if hue is None:
        d = d.assign(_series=y)
        hue_col, levels = "_series", [y]
    else:
        hue_col, levels = hue, _order(d, hue, order)
        d = d[d[hue].isin(levels)]
    if palette is None:
        palette = palette_for(levels)
    lw_line = mpl.rcParams["lines.linewidth"]

    rows = []
    for level in levels:
        color = palette[level]
        sub = d[d[hue_col] == level]
        xv = sub[x].to_numpy(dtype=float)
        yv = sub[y].to_numpy(dtype=float)
        n = len(xv)
        ax.scatter(xv, yv, s=point_size ** 2, color=color, alpha=alpha,
                   linewidths=0, zorder=2, rasterized=rasterize_points,
                   label=str(level))

        row = {"n": n, "pearson_r": np.nan, "pearson_p": np.nan,
               "spearman_rho": np.nan, "spearman_p": np.nan}
        if fit:
            row.update(slope=np.nan, intercept=np.nan, r2=np.nan)
        if n >= 3 and np.ptp(xv) > 0 and np.ptp(yv) > 0:
            lr = _st.linregress(xv, yv)
            sp = _st.spearmanr(xv, yv)
            row.update(pearson_r=lr.rvalue, pearson_p=lr.pvalue,
                       spearman_rho=sp.statistic, spearman_p=sp.pvalue)
            if fit:
                row.update(slope=lr.slope, intercept=lr.intercept,
                           r2=lr.rvalue ** 2)
                xs = np.linspace(xv.min(), xv.max(), 100)
                yhat = lr.intercept + lr.slope * xs
                ax.plot(xs, yhat, color=color, linewidth=lw_line, zorder=3)
                if ci is not None:
                    resid = yv - (lr.intercept + lr.slope * xv)
                    s_err = np.sqrt(np.sum(resid ** 2) / (n - 2))
                    sxx = np.sum((xv - xv.mean()) ** 2)
                    tval = _st.t.ppf(0.5 + ci / 200, n - 2)
                    half = tval * s_err * np.sqrt(1 / n + (xs - xv.mean()) ** 2 / sxx)
                    ax.fill_between(xs, yhat - half, yhat + half, color=color,
                                    alpha=0.25, linewidth=0, zorder=1)
        rows.append(row)

    if identity_line:
        ax.axline((0, 0), slope=1, color="0.5", linestyle="--",
                  linewidth=mpl.rcParams["axes.linewidth"], zorder=0)

    if hue is not None and legend:
        ax.legend()
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    return pd.DataFrame(rows, index=pd.Index(levels, name=hue))


def stacked_bar(
    data,
    x,
    hue,
    ax,
    order=None,
    hue_order=None,
    palette=None,
    colors="shades",
    base_color=None,
    count=None,
    percent=True,
    width=0.6,
    show_n=True,
    labels=False,
    label_min=5,
    orient="v",
    legend=True,
):
    """Stacked bars of category proportions per group (instead of pies).

    data   : tidy DataFrame; x = group (condition), hue = category. Each row
             is one observation (all rows pooled), or pass `count` = column
             with counts that are summed.
    percent: True -> each bar sums to 100 %; False -> raw counts.

    Colours of the categories (first category = bottom / left = lightest):
      colors="shades"   each bar in shades of its own condition colour
                        (`palette` or palette_for(order): scheme colour, or
                        the accent colour for conditions not in the scheme);
                        legend in greys.
      colors="single"   all bars in shades of `base_color` (a colour, a
                        condition name or "accent"; default: the first
                        condition's colour).
      colors="distinct" Okabe-Ito colour per category (DEFAULT_CYCLE).
      colors=<name>     any matplotlib / seaborn colormap, e.g. "viridis".
      colors=<dict>     {category: colour}.

    Segments are separated by thin white lines. show_n writes "n = …" at the
    end of each bar; labels=True writes the percentage into segments of at
    least `label_min` %. orient="h" draws horizontal bars.

    Returns a DataFrame indexed by (group, category) with count, percent and
    n (total of the group).
    """
    if orient not in ("v", "h"):
        raise ValueError(f'orient must be "v" or "h", not {orient!r}')
    order = _order(data, x, order)
    hue_order = _order(data, hue, hue_order)
    if palette is None:
        palette = palette_for(order)

    d = data[data[x].isin(order) & data[hue].isin(hue_order)]
    grouped = d.groupby([x, hue], observed=True)
    counts = grouped.size() if count is None else grouped[count].sum()
    table = (counts.unstack(hue)
             .reindex(index=order, columns=hue_order).fillna(0))
    if np.allclose(table, table.round()):  # whole counts stay integers
        table = table.round().astype(int)
    n = table.sum(axis=1)
    pct = table.div(n.where(n > 0), axis=0) * 100
    values = pct if percent else table

    # colours: per bar {group: [colour per category]} + legend colours
    k = len(hue_order)
    if isinstance(colors, dict):
        cats = [colors[c] for c in hue_order]
        bar_cols, leg_cols = {g: cats for g in order}, cats
    elif colors == "shades":
        bar_cols = {g: shades(palette[g], k) for g in order}
        leg_cols = shades("#808080", k)
    elif colors == "single":
        base = palette[order[0]] if base_color is None else base_color
        cats = shades(base, k)
        bar_cols, leg_cols = {g: cats for g in order}, cats
    elif colors == "distinct":
        if k > len(DEFAULT_CYCLE):
            raise ValueError(f'colors="distinct" supports at most '
                             f"{len(DEFAULT_CYCLE)} categories, not {k}.")
        cats = DEFAULT_CYCLE[:k]
        bar_cols, leg_cols = {g: cats for g in order}, cats
    else:  # colormap name
        cats = sns.color_palette(colors, k)
        bar_cols, leg_cols = {g: cats for g in order}, cats

    vertical = orient == "v"
    bar = ax.bar if vertical else ax.barh
    for i, g in enumerate(order):
        start = 0.0
        for j, c in enumerate(hue_order):
            v = values.loc[g, c]
            if not v > 0:
                continue
            col = bar_cols[g][j]
            kw = dict(bottom=start) if vertical else dict(left=start)
            bar(i, v, width, color=col, edgecolor="white", linewidth=0.5,
                zorder=2, **kw)
            if labels and pct.loc[g, c] >= label_min:
                mid = start + v / 2
                lum = sns.utils.relative_luminance(col)
                ax.text(i if vertical else mid, mid if vertical else i,
                        f"{pct.loc[g, c]:.0f}%", ha="center", va="center",
                        color="white" if lum < 0.408 else "black", zorder=3)
            start += v

    top = 100.0 if percent else float(values.sum(axis=1).max())
    if show_n:
        for i, g in enumerate(order):
            end = float(values.loc[g].sum()) if not percent else 100.0
            if vertical:
                ax.annotate(f"n = {int(n[g])}", (i, end), xytext=(0, 2),
                            textcoords="offset points", ha="center",
                            va="bottom")
            else:
                ax.annotate(f"n = {int(n[g])}", (end, i), xytext=(2, 0),
                            textcoords="offset points", ha="left",
                            va="center")

    # category axis
    ticks = range(len(order))
    lim = (-0.5, len(order) - 0.5)
    vlabel = "Percentage (%)" if percent else "Count"
    head = 1.1 if show_n else 1.0  # room for "n = …"
    if vertical:
        ax.set_xticks(ticks, [str(g) for g in order])
        ax.set_xlim(lim)
        ax.set_ylim(0, top * head)
        ax.spines["left"].set_bounds(0, top)
        if percent:
            ax.set_yticks(range(0, 101, 25))
        ax.set_xlabel(x)
        ax.set_ylabel(vlabel)
    else:
        ax.set_yticks(ticks, [str(g) for g in order])
        ax.set_ylim(lim[::-1])  # first group on top
        ax.set_xlim(0, top * (1.2 if show_n else 1.0))
        ax.spines["bottom"].set_bounds(0, top)
        if percent:
            ax.set_xticks(range(0, 101, 25))
        ax.set_ylabel(x)
        ax.set_xlabel(vlabel)

    if legend:
        from matplotlib.patches import Patch

        handles = [Patch(facecolor=leg_cols[j], edgecolor="none",
                         label=str(c)) for j, c in enumerate(hue_order)]
        if vertical:  # top of the stack first, like the bar
            handles = handles[::-1]
        ax.legend(handles=handles, loc="center left",
                  bbox_to_anchor=(1.0, 0.5), title=hue)

    out = pd.DataFrame({"count": table.stack(), "percent": pct.stack()})
    out["n"] = n.reindex(out.index.get_level_values(0)).to_numpy()
    return out


def add_brackets(
    ax,
    data,
    x,
    y,
    comparisons,
    order=None,
    pair=None,
    show_ns=False,
    label="stars",
):
    """Test group pairs and draw significance brackets above them.

    For categorical plots with groups at x = 0, 1, … (strip_mean_sd,
    dist_strip, paired_lines). Call after drawing the plot, with the same
    data, x, y and order.

    comparisons : list of group pairs, e.g. [("Control", "A"), ("A", "B")].
    pair        : None -> independent groups, statistical_analysis();
                  column name (replicate id) -> paired_analysis() on the
                  replicates present in both groups.
    All comparisons of one call are one family: p-values are Holm-corrected
    (one comparison: unchanged). Stars (*** < 0.001, ** < 0.01, * < 0.05)
    use the adjusted p-value.
    show_ns     : also draw brackets labelled "ns" (default: only significant).
    label       : "stars" or "p" ("p = 0.012", "p < 0.001", adjusted).

    Brackets start above the highest point / mean + SD of the groups they
    span and are stacked without overlap; the y-axis is extended to fit.

    Returns a DataFrame per comparison: group1, group2, test, statistic, p,
    p_adj, stars, n1, n2, notes, drawn.
    """
    if label not in ("stars", "p"):
        raise ValueError(f'label must be "stars" or "p", not {label!r}')
    order = _order(data, x, order)
    pos = {g: i for i, g in enumerate(order)}
    for g1, g2 in comparisons:
        for g in (g1, g2):
            if g not in pos:
                raise ValueError(f"{g!r} is not a group in {x!r}.")

    d = data.dropna(subset=[y])
    if pair is not None:
        dup = d.duplicated([pair, x], keep=False)
        if dup.any():
            raise ValueError(f"More than one value per {pair} and {x}; "
                             "average technical replicates first.")
        wide = d.pivot(index=pair, columns=x, values=y)

    results = []
    for g1, g2 in comparisons:
        if pair is None:
            res = statistical_analysis(d.loc[d[x] == g1, y],
                                       d.loc[d[x] == g2, y])
        else:
            res = paired_analysis(wide[g1], wide[g2])
        results.append(res)
    p_adj = holm([r.pvalue for r in results])

    rows = []
    for (g1, g2), res, pa in zip(comparisons, results, p_adj):
        stars = get_stars(pa)
        rows.append(dict(group1=g1, group2=g2, test=res.test,
                         statistic=res.statistic, p=res.pvalue, p_adj=pa,
                         stars=stars, n1=res.n1, n2=res.n2,
                         notes="; ".join(res.notes),
                         drawn=show_ns or stars != "ns"))
    table = pd.DataFrame(rows)

    # --- drawing ---------------------------------------------------------
    grp = d.groupby(x, observed=True)[y]
    top = (grp.mean() + grp.std().fillna(0)).combine(grp.max(), max)
    heights = np.array([top.get(g, -np.inf) for g in order], dtype=float)
    lo, hi = ax.get_ylim()
    span = hi - lo
    gap, tip, text_h = 0.04 * span, 0.02 * span, 0.08 * span
    lw = mpl.rcParams["axes.linewidth"]

    # narrow brackets first, so wider ones stack above them
    todo = sorted((r for r in table.itertuples() if r.drawn),
                  key=lambda r: (abs(pos[r.group2] - pos[r.group1]),
                                 min(pos[r.group1], pos[r.group2])))
    new_top = hi
    for r in todo:
        i1, i2 = sorted((pos[r.group1], pos[r.group2]))
        yb = np.max(heights[i1:i2 + 1]) + gap + tip
        ax.plot([i1, i1, i2, i2], [yb - tip, yb, yb, yb - tip], color="black",
                linewidth=lw, clip_on=False, zorder=10)
        if label == "stars":
            txt = r.stars
        else:
            txt = "p < 0.001" if r.p_adj < 0.001 else f"p = {r.p_adj:.3f}"
        ax.text((i1 + i2) / 2, yb, txt, ha="center", va="bottom",
                zorder=10)
        heights[i1:i2 + 1] = yb + text_h
        new_top = max(new_top, yb + text_h)
    ax.set_ylim(lo, max(hi, new_top))
    return table


def rotate_xticklabels(ax, rotation=45):
    """Rotate x tick labels so their ends line up with the ticks."""
    for label in ax.get_xticklabels():
        label.set_rotation(rotation)
        label.set_horizontalalignment("right")
        label.set_rotation_mode("anchor")
