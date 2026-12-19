"""Colours used throughout the thesis.

The colour scheme lives in the user's GitHub gist (GIST_URL): an "accent"
colour plus one fixed colour per condition, so a condition looks the same in
every figure. At import the gist is fetched (2 s timeout); without internet,
or with the environment variable THESISPLOT_OFFLINE=1, the copy stored in the
package (colorscheme.json, refreshed at `pip install` / `pip install -U`)
is used. SCHEME_SOURCE says which one ("gist" or "stored").

Conditions not in the scheme, and single series, are drawn in ACCENT.
"""

import json
import os
import re
import urllib.request
import warnings
from importlib import resources

GIST_URL = ("https://gist.githubusercontent.com/Julian-We/"
            "de93701cad3c72bf402e750096541ca8/raw/pth_colorscheme.json")
STORED_SCHEME = "colorscheme.json"
FETCH_TIMEOUT = 2.0  # seconds

# Alternative names -> scheme key (matched like condition names, see _key)
ALIASES = {"ctrl": "control"}


def _parse_scheme(text):
    """Parse the scheme JSON (trailing commas tolerated) and check it."""
    from matplotlib.colors import is_color_like

    data = json.loads(re.sub(r",\s*([}\]])", r"\1", text))
    if not isinstance(data, dict) or "accent" not in data:
        raise ValueError('colour scheme must be a JSON object with "accent"')
    for key, value in data.items():
        if not (isinstance(key, str) and isinstance(value, str)
                and is_color_like(value)):
            raise ValueError(f"invalid colour scheme entry {key!r}: {value!r}")
    return data


def _fetch_gist():
    with urllib.request.urlopen(GIST_URL, timeout=FETCH_TIMEOUT) as response:
        return response.read().decode("utf-8")


def _stored_text():
    return (resources.files(__package__) / STORED_SCHEME).read_text(
        encoding="utf-8")


def _offline():
    return os.environ.get("THESISPLOT_OFFLINE", "").lower() in ("1", "true", "yes")


def _load_scheme():
    """Return (scheme dict, source): the gist if reachable and valid, else
    the stored copy."""
    if not _offline():
        try:
            return _parse_scheme(_fetch_gist()), "gist"
        except Exception:  # no network, timeout, bad JSON, invalid colour
            pass
    return _parse_scheme(_stored_text()), "stored"


SCHEME, SCHEME_SOURCE = _load_scheme()
ACCENT = SCHEME["accent"]
# one fixed colour per condition (everything in the scheme except "accent")
CONDITION_COLORS = {k: v for k, v in SCHEME.items() if k != "accent"}


def _key(name):
    """Normalise a condition name: case, spaces, '-' and '_' are ignored."""
    return re.sub(r"[\s\-_]", "", str(name)).lower()


def color_for(name):
    """Scheme colour of a condition name (case-insensitive, aliases
    resolved), ACCENT for "accent", otherwise None."""
    k = _key(name)
    if k == "accent":
        return ACCENT
    aliases = {_key(a): _key(t) for a, t in ALIASES.items()}
    k = aliases.get(k, k)
    lookup = {_key(c): col for c, col in CONDITION_COLORS.items()}
    return lookup.get(k)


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

# Distinct colours for categories (stacked_bar(colors="distinct"))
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
    from the scheme or "accent".
    """
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap, to_rgb

    color = color_for(color) or color
    if n == 1:
        return [to_rgb(color)]
    cmap = LinearSegmentedColormap.from_list(
        "shades", [lighten(color, light), color, darken(color, dark)])
    return [tuple(float(v) for v in cmap(t)[:3]) for t in np.linspace(0, 1, n)]


def palette_for(conditions):
    """Return {condition: colour} for the given conditions.

    Conditions in the scheme get their fixed colour (names matched
    case-insensitively, ignoring spaces, '-' and '_'; ALIASES resolved);
    all others get ACCENT. Warns when two or more conditions fall back to
    ACCENT, because they would look identical.
    """
    out, unlisted = {}, []
    for cond in conditions:
        col = color_for(cond)
        if col is None:
            col = ACCENT
            unlisted.append(cond)
        out[cond] = col
    if len(unlisted) >= 2:
        warnings.warn(
            f"{len(unlisted)} conditions are not in the colour scheme and are "
            f"all drawn in the accent colour: {unlisted}. Add them to the "
            "gist or pass a palette.",
            UserWarning,
            stacklevel=2,
        )
    return out
