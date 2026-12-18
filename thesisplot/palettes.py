"""Colours used throughout the thesis.

Assign each experimental condition ONE colour here and use it in every
figure, so a condition looks the same in every chapter.
"""

# Okabe & Ito (2008) colour-blind-safe palette
OKABE_ITO = {
    "black": "#000000",
    "orange": "#E69F00",
    "skyblue": "#56B4E9",
    "green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
    "grey": "#999999",
}

# Fill in your conditions, e.g.
#   "Control": OKABE_ITO["grey"],
#   "Dnd1 + Nanos3": OKABE_ITO["blue"],
CONDITION_COLORS = {
}

# Fallback order for conditions not listed above
DEFAULT_CYCLE = [
    OKABE_ITO["blue"],
    OKABE_ITO["vermillion"],
    OKABE_ITO["green"],
    OKABE_ITO["orange"],
    OKABE_ITO["purple"],
    OKABE_ITO["skyblue"],
    OKABE_ITO["yellow"],
    OKABE_ITO["grey"],
]

# Recommended colormaps
SEQUENTIAL = "viridis"   # intensities, counts, expression
DIVERGING = "vlag"       # fold changes, correlations; centre at 0


def lighten(color, amount=0.5):
    """Mix a colour with white. amount=0 -> unchanged, 1 -> white."""
    from matplotlib.colors import to_rgb

    r, g, b = to_rgb(color)
    return (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)


def darken(color, amount=0.5):
    """Mix a colour with black. amount=0 -> unchanged, 1 -> black."""
    from matplotlib.colors import to_rgb

    return tuple(v * (1 - amount) for v in to_rgb(color))


def shades(color, n, light=0.75, dark=0.45):
    """n shades of one colour, from light (first) to dark (last).

    Runs from `color` mixed with white (`light`) through the colour itself to
    `color` mixed with black (`dark`). `color` may also be a condition name
    from CONDITION_COLORS.
    """
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap, to_rgb

    color = CONDITION_COLORS.get(color, color)
    if n == 1:
        return [to_rgb(color)]
    cmap = LinearSegmentedColormap.from_list(
        "shades", [lighten(color, light), color, darken(color, dark)])
    return [tuple(float(v) for v in cmap(t)[:3]) for t in np.linspace(0, 1, n)]


def palette_for(conditions):
    """Return {condition: colour} for the given conditions.

    Conditions in CONDITION_COLORS keep their fixed colour; others get the
    next unused colour from DEFAULT_CYCLE.
    """
    used = set(CONDITION_COLORS.values())
    free = [c for c in DEFAULT_CYCLE if c not in used]
    out = {}
    for cond in conditions:
        if cond in CONDITION_COLORS:
            out[cond] = CONDITION_COLORS[cond]
        else:
            if not free:
                raise ValueError("Too many conditions without a fixed colour.")
            out[cond] = free.pop(0)
    return out
