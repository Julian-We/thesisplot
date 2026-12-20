# thesisplot

One figure style for all thesis repositories: Arial, sizes for an 11 pt
thesis, fixed colours per condition (from the colour-scheme gist), plot
helpers, shared statistics with significance brackets, PDF + SVG export.

## Install

Put this folder in its own git repository, tag a version, then in each
analysis repository:

```bash
pip install "git+https://github.com/<you>/thesisplot.git@v1.0.0"
# or, while still editing the style:
pip install -e /path/to/thesisplot
```

## Use

```python
import matplotlib.pyplot as plt
import thesisplot as tp

tp.use()
fig, ax = plt.subplots(figsize=(tp.cm(4), tp.cm(6)))   # panel size in cm
stats = tp.strip_mean_sd(df, x="Condition", y="OnTarget", ax=ax)
tp.rotate_xticklabels(ax)
tp.save(fig, "my_figure")      # figures/my_figure.pdf and .svg
```

Without the helpers, `plt.style.use("thesisplot.thesis")` applies the style only.

Call `tp.use()` **before** creating the figure, and save with `tp.save()`, not
`fig.savefig()`:

- `tp.save()` always embeds TrueType fonts in the PDF and writes SVG text as
  editable text (not curves), whatever the current rcParams are.
- It refuses to save when any text would not be in Arial. The `ValueError`
  lists that text. The usual cause is that the style was not active when the
  figure was made: `tp.use()` was missing, or the style was reset afterwards
  with `plt.rcdefaults()`, `plt.style.use("default")`, etc.
  `check_fonts=False` saves anyway.
- `fig.savefig()` with the style not active gives what Illustrator shows as
  *DejaVu Sans*, and SVGs with outlined text.

In scripts that only save figures, select the Agg backend before importing
pyplot; the macOS screen backend rounds the figure size down to 0.01 in:

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
```

## Colours

The colour scheme lives in a GitHub gist (`pth_colorscheme.json`): an
`accent` colour plus one colour per condition, e.g.

```json
{"accent": "#9C3D1E", "control": "#888888", "tdrd7aKD": "#379acc"}
```

- **Where the colours come from:** at `import thesisplot` the gist is fetched
  (2 s timeout). Without internet, the copy stored in the package is used
  (`thesisplot/colorscheme.json`; refreshed from the gist at every
  `pip install` / `pip install -U`). `tp.SCHEME_SOURCE` is `"gist"` or
  `"stored"`. `THESISPLOT_OFFLINE=1` skips the fetch and always uses the stored
  copy – use it for final figures so they are exactly reproducible.
- **Conditions in the scheme** get their colour. Names are matched ignoring
  case, spaces, `-` and `_` ("Control", "Tdrd7a KD", …); aliases such as
  `ctrl` → `control` are in `palettes.ALIASES`.
- **Everything else** – conditions not in the scheme and single series
  (no `hue`) – is drawn in the **accent** colour. When two or more
  conditions in one plot fall back to accent (they would look identical),
  a warning is shown; pass `palette={...}` or add them to the gist.
- `tp.color_for(name)`, `tp.ACCENT`, `tp.CONDITION_COLORS`, `tp.shades(color, n)`
  (`color` may be a condition name or `"accent"`).
- Okabe-Ito (`tp.OKABE_ITO`) is used for distinct categories
  (`stacked_bar(colors="distinct")`).

The gist must be valid JSON for other tools; thesisplot tolerates a trailing
comma.

## Plot types

### Few points per group – `strip_mean_sd`

All points plus mean ± SD (sample SD). See `examples/strip_mean_sd.py`.

### Many points per group – `dist_strip`

```python
stats = tp.dist_strip(df, x="Condition", y="Intensity", ax=ax, kind="box")     # or "violin"
```

Box or violin per group with every data point overlaid (light, jittered).
Summary shown is **median and IQR**, not mean ± SD:

- `kind="box"`: box Q1–Q3, line at the median, whiskers to the most extreme
  point within 1.5 × IQR (Tukey); no separate outlier markers.
- `kind="violin"`: kernel density (Scott's bandwidth), cut at the data range,
  all violins equally wide; dotted lines at Q1 and Q3, dashed line at the
  median (seaborn `inner="quart"`).

Returns n, mean, SD, median, Q1, Q3 (and whisker ends for the box) per group.
`rasterize_points=True` turns the points into an embedded image to keep files
small. See `examples/dist_strip.py`.

### Paired / matched samples – `paired_lines`

```python
stats = tp.paired_lines(df, x="Condition", y="Signal", ax=ax, pair="Embryo")
```

One row per replicate and condition; `pair` names the replicate column (one
value per replicate and condition, otherwise an error). Points sit at the
condition positions without jitter; a thin grey line joins each replicate's
values in neighbouring conditions. A replicate missing a condition keeps its
points but gets no line to or from that condition. Mean ± SD of each condition
is drawn on top of its points (`show_mean_sd=False` to hide it).

Returns n, mean, SD per condition and `n_pairs`, the number of replicates with
a value in every condition (the n of a paired test). See
`examples/paired_lines.py`.

### Time course / dose response – `line_mean_sd`

```python
stats = tp.line_mean_sd(df, x="Time (hpf)", y="Area", ax=ax, hue="Condition",
                        unit="Embryo")   # unit optional
ax.set_xscale("log")                     # for doses (0 cannot be shown)
```

`x` is numeric; one line per `hue` level (`hue=None`: one series), through
the mean at each x value, with a shaded mean ± SD band and all points. Means
are taken per exact x value – bin nearly-equal times first. Where an x value
has only one point the band has a gap (SD undefined). `unit` joins repeated
measurements of the same replicate with thin lines. `legend=True` adds a
frameless legend with the condition names.

Returns n, mean, SD per condition and x value. See `examples/line_mean_sd.py`.

### Matrices – `heatmap`

```python
m = tp.heatmap(expr, ax=ax, cbar_label="Expression (TPM)")              # viridis
m = tp.heatmap(corr, ax=ax, center=0, vmin=-1, vmax=1, annot=True)     # vlag
```

`data` is a wide matrix (index → rows, columns → columns), e.g. from
`df.pivot(...)` or `df.corr()`. Without `center` the colormap is `viridis`;
with `center` it is `vlag` centred there, with symmetric limits unless
`vmin`/`vmax` are given. Every row and column is labelled; missing values stay
empty (transparent in the file). `annot=True` writes the values (`fmt`), and
`rasterized=True` keeps PDFs of large matrices small. `row_order` / `col_order`
reorder; there is no clustering.

Returns the matrix as drawn, with `.attrs` = vmin, vmax, center, cmap. See
`examples/heatmap.py`.

### Two continuous variables – `scatter_reg`

```python
stats = tp.scatter_reg(df, x="Size", y="Intensity", ax=ax, hue="Condition", fit=True)
stats = tp.scatter_reg(reps, x="Replicate 1", y="Replicate 2", ax=ax, identity_line=True)
```

Points per condition (`hue` optional). `fit=True` draws an ordinary
least-squares line per condition over the range of its x values, with a shaded
confidence band (`ci=95`, from the t distribution – exact, no bootstrap;
`ci=None` for none). `identity_line=True` adds a dashed y = x line.

Returns per condition: n, Pearson r and p, Spearman ρ and p (always; NaN for
n < 3) and, with `fit=True`, slope, intercept and r². The Pearson p-value is
also the p-value of the slope. See `examples/scatter_reg.py`.

### Category proportions – `stacked_bar`

```python
stats = tp.stacked_bar(df, x="Condition", hue="Phenotype", ax=ax,
                       hue_order=["Normal", "Mild", "Severe"])
```

The scientific alternative to pie charts: one bar per group, stacked by
category, summing to 100 % (`percent=False`: raw counts). Each row is one
observation and all rows are pooled; for pre-counted data pass `count="column"`.
"n = …" is written at the end of each bar (`show_n=False` to hide);
`labels=True` writes percentages into segments of at least `label_min` %.
`orient="h"` gives horizontal bars. The legend sits right of the axes.

Category colours (`colors=`), first category lightest:

| `colors=` | Colours |
|---|---|
| `"shades"` (default) | each bar in shades of its own condition colour (accent for conditions not in the scheme); legend in greys |
| `"single"` | all bars in shades of `base_color` (colour, condition name or `"accent"`; default first condition's colour) |
| `"distinct"` | Okabe-Ito colour per category |
| colormap name | e.g. `"viridis"`, `"mako"` |
| dict | `{category: colour}` |

`tp.shades(color, n)` gives the shades on their own. Returns count, percent
and n per group and category. See `examples/stacked_bar.py`.

## Statistics

```python
res = tp.statistical_analysis(group_a, group_b)
res.test, res.statistic, res.pvalue, res.stars   # also n1, n2, normality_p1/2, notes
test_type, statistic, p_value = res              # old utils.py style still works
```

Same logic as the old `utils.py`: D'Agostino-Pearson normality test on both
groups (alpha 0.05); both normal -> Student's t-test, otherwise Mann-Whitney U
(two-sided). Groups with n < 8 cannot be tested for normality and are treated
as not normal (see `res.notes`).

Paired / matched data (same replicate at the same position in both arrays):

```python
res = tp.paired_analysis(before, after)
```

Normality test on the paired differences: normal -> paired t-test, otherwise
Wilcoxon signed-rank test (two-sided; pairs with difference 0 are dropped,
scipy default). Pairs with a missing value are dropped; n < 8 -> Wilcoxon.
Everything dropped is listed in `res.notes`.

Several comparisons in one figure: `tp.holm(pvalues)` gives Holm-Bonferroni
adjusted p-values.

Plots show mean ± SD even when a rank test (Mann-Whitney U, Wilcoxon) was
used; name the test in the figure legend.

### Significance brackets – `add_brackets`

```python
tp.strip_mean_sd(df, x="Condition", y="OnTarget", ax=ax)
res = tp.add_brackets(ax, df, x="Condition", y="OnTarget",
                      comparisons=[("Control", "A"), ("Control", "B")])
# paired:  tp.add_brackets(..., pair="Embryo")
```

Runs the tests itself: `statistical_analysis` for independent groups, or
`paired_analysis` on complete pairs when `pair` names the replicate column.
All comparisons of one call are Holm-corrected together; stars use the
adjusted p. Only significant brackets are drawn (`show_ns=True` for "ns" too);
`label="p"` writes "p = 0.012" instead of stars. Brackets stack above the
data and the y-axis is extended. Works on `strip_mean_sd`, `dist_strip` and
`paired_lines` (groups at x = 0, 1, …).

Returns one row per comparison (test, statistic, p, p_adj, stars, n1, n2,
notes, drawn) for the figure legend and methods. See `examples/add_brackets.py`.

## Font sizes (at printed size)

| Element | Size |
|---|---|
| Titles, figure titles | 9 pt bold |
| Axis labels | 8 pt bold |
| Tick labels, legend | 7 pt |
| Other text | 8 pt |

Change them in `thesisplot/thesis.mplstyle`.

Math text (`$...$`) is also set in Arial, e.g. for italic gene names:

```python
ax.set_title(r"$\it{tdrd7a}$ KD")                    # Arial Italic
ax.set_ylabel(r"$\mathbfit{nanos3}$ intensity (a.u.)")  # Arial Bold Italic (bold labels)
ax.set_ylabel(r"Area ($\mu$m$^2$)")
```

Symbols that Arial lacks fall back to matplotlib's math font, and `tp.save()`
then refuses to save the figure.

## Panel sizes and Illustrator

Make each panel at its final size in cm (`figsize=(tp.cm(w), tp.cm(h))`),
place the PDF/SVG in Illustrator at **100 %** (no scaling), and include the
assembled figure in LaTeX without scaling (`\includegraphics{fig.pdf}`, no
`width=`). Any scaling changes the printed font sizes. `TEXTWIDTH_PT` /
`tp.figsize()` in `sizes.py` are not needed for this workflow.

## Before final figures

- Arial must be installed on the computer that makes the figures
  (`tp.use()` warns if it is missing).
- Check embedded fonts: `pdffonts figures/my_figure.pdf` should list
  Arial as TrueType, embedded (`tp.save()` already refuses other fonts).
- For final figures set `THESISPLOT_OFFLINE=1`, so the colours come from the
  installed copy and cannot change when the gist changes (see Colours).
- For plots with very many points, use `rasterize_points=True`
  (`dist_strip`, `scatter_reg`) or `rasterized=True` (`heatmap`).

## Development

```bash
conda activate thesisplot        # Python 3.12 env for this package
pip install -e ".[dev]"
pytest -q
python examples/<name>.py        # writes figures/<name>*.pdf and .svg
pdffonts figures/<name>.pdf      # Arial, TrueType, embedded
pdftoppm -r 400 -png -singlefile figures/<name>.pdf /tmp/<name>   # look at it
```

`pdffonts` / `pdftoppm` come from poppler (`brew install poppler`).
