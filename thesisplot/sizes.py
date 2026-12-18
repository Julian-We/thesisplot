"""Figure sizes that match the LaTeX text block.

Create every figure at its final printed size and include it in LaTeX
WITHOUT scaling (\\includegraphics{fig.pdf}, no width=...). Then 8 pt in
Python is exactly 8 pt on the printed page.

TEXTWIDTH_PT must match your thesis. To check it, put this in the document
body once and compile:

    \\showthe\\textwidth      % value is printed in the .log file
    or: \\the\\textwidth       % value is typeset on the page

The value below (360 pt) is the default of the LaTeX book class at 11 pt
on A4. Your thesis.sty may change the margins, so replace it with the
measured value.
"""

TEXTWIDTH_PT = 360.0  # <-- replace with the value of \the\textwidth
PT_PER_INCH = 72.27   # TeX points per inch

FULL = TEXTWIDTH_PT / PT_PER_INCH  # full text width in inches
HALF = FULL / 2
THIRD = FULL / 3
QUARTER = FULL / 4


def figsize(width=1.0, height=None, aspect=None):
    """Return (width, height) in inches.

    width  : fraction of the text width (<= 1) or absolute inches (> 1).
    height : height in inches. If omitted, aspect is used.
    aspect : height / width. Default 0.75.
    """
    w = FULL * width if width <= 1 else float(width)
    if height is None:
        height = w * (0.75 if aspect is None else aspect)
    return (w, height)


def cm(value):
    """Convert centimetres to inches (matplotlib uses inches)."""
    return value / 2.54
