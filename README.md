# thesisplot

One figure style for all thesis repositories: Arial, sizes for an 11 pt
thesis, fixed colours per condition, mean ± SD helper, PDF + SVG export.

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
fig, ax = plt.subplots(figsize=tp.figsize(0.3, 2.4))
stats = tp.strip_mean_sd(df, x="Condition", y="OnTarget", ax=ax)
tp.rotate_xticklabels(ax)
tp.save(fig, "my_figure")      # figures/my_figure.pdf and .svg
```

Without the helpers, `plt.style.use("thesisplot.thesis")` applies the style only.

## Font sizes (at printed size)

| Element | Size |
|---|---|
| Titles, figure titles | 9 pt bold |
| Axis labels | 8 pt bold |
| Tick labels, legend | 7 pt |
| Other text | 8 pt |

Change them in `thesisplot/thesis.mplstyle`.

## LaTeX

Set `TEXTWIDTH_PT` in `thesisplot/sizes.py` to the value of `\the\textwidth`
of your thesis. Then include figures without scaling:

```latex
\includegraphics{figures/my_figure.pdf}
```

Scaling (`width=...`) changes the printed font size.

## Before final figures

- Arial must be installed on the computer that makes the figures
  (`tp.use()` warns if it is missing).
- Check embedded fonts: `pdffonts figures/my_figure.pdf` should list
  Arial as TrueType, embedded.
- Fill in `CONDITION_COLORS` in `thesisplot/palettes.py`.
- For plots with very many points, pass `rasterized=True` to keep PDFs small.
