"""Chart palette and Plotly layout defaults.

Colour is assigned by *slot*, not by row order, so a discipline keeps its hue
across every chart on the page and filtering a series never repaints the ones
that remain. Each trace records its slot in ``meta`` so the page's theme toggle
can re-colour a rendered figure without rebuilding it.

Slots are used as a contiguous prefix of the documented order (1..8, 1..6,
1..3). That order is what carries the colourblind separation between adjacent
series, so it is not re-shuffled per chart.
"""

from __future__ import annotations

# Categorical slots, light surface then dark surface.
CATEGORICAL_LIGHT = [
    "#2a78d6",  # 1 blue
    "#eb6834",  # 2 orange
    "#1baf7a",  # 3 aqua
    "#eda100",  # 4 yellow
    "#e87ba4",  # 5 magenta
    "#008300",  # 6 green
    "#4a3aa7",  # 7 violet
    "#e34948",  # 8 red
]
CATEGORICAL_DARK = [
    "#3987e5",
    "#d95926",
    "#199e70",
    "#c98500",
    "#d55181",
    "#008300",
    "#9085e9",
    "#e66767",
]

SEQUENTIAL_BLUE = [
    "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec",
    "#5598e7", "#3987e5", "#2a78d6", "#256abf", "#1c5cab",
]

# Ordinal steps, for discrete ordered categories such as a set of cycles.
# The step nearest the surface still has to clear 2:1 against it, so the light
# ramp starts no lighter than step 250 and the dark ramp goes no darker than
# step 600.
ORDINAL_LIGHT = ["#86b6ef", "#2a78d6", "#104281"]
ORDINAL_DARK = ["#9ec5f4", "#3987e5", "#184f95"]

# For a single measure where only a few categories are the point, the rest
# recede to a neutral rather than taking a hue they have not earned.
MUTED_MARK_LIGHT = "#c3c2b7"
MUTED_MARK_DARK = "#4a4a47"

# Diverging: blue (below) to red (above) through a neutral grey.
DIVERGING_LIGHT = [
    [0.0, "#1c5cab"], [0.25, "#86b6ef"], [0.5, "#f0efec"],
    [0.75, "#e88b8b"], [1.0, "#b02b2b"],
]
DIVERGING_DARK = [
    [0.0, "#3987e5"], [0.25, "#256abf"], [0.5, "#383835"],
    [0.75, "#c05252"], [1.0, "#e66767"],
]

INK = {
    "light": {
        "surface": "#fcfcfb",
        "page": "#f9f9f7",
        "primary": "#0b0b0b",
        "secondary": "#52514e",
        "muted": "#898781",
        "grid": "#e1e0d9",
        "axis": "#c3c2b7",
    },
    "dark": {
        "surface": "#1a1a19",
        "page": "#0d0d0d",
        "primary": "#ffffff",
        "secondary": "#c3c2b7",
        "muted": "#898781",
        "grid": "#2c2c2a",
        "axis": "#383835",
    },
}

FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'

# Fixed slot per discipline. Order matters: it is the validated adjacency.
DISCIPLINE_SLOTS: dict[str, int] = {
    "computing": 0,
    "physical_sciences": 1,
    "engineering": 2,
    "medicine": 3,
    "nursing_midwifery": 4,
    "psychology": 5,
    "business": 6,
    "creative_arts": 7,
}

# Fixed slot per measure, for charts where the discipline is the facet.
MEASURE_SLOTS: dict[str, int] = {
    "applications": 0,
    "acceptances": 1,
    "offers": 2,
}

# Fixed slot per teaching subject. Computing and physics deliberately keep the
# hues their UCAS counterparts use.
TEACHER_SUBJECT_SLOTS: dict[str, int] = {
    "Computing": 0,
    "Computer Science": 0,
    "Physics": 1,
    "Chemistry": 2,
    "Mathematics": 3,
    "Biology": 4,
    "English": 5,
}


def colour(slot: int, mode: str = "light") -> str:
    palette = CATEGORICAL_LIGHT if mode == "light" else CATEGORICAL_DARK
    return palette[slot % len(palette)]


def ordinal(step: int, mode: str = "light") -> str:
    palette = ORDINAL_LIGHT if mode == "light" else ORDINAL_DARK
    return palette[step % len(palette)]


def muted_mark(mode: str = "light") -> str:
    return MUTED_MARK_LIGHT if mode == "light" else MUTED_MARK_DARK


def base_layout(mode: str = "light", height: int = 420) -> dict:
    """Layout defaults: recessive chrome, generous padding, unified hover."""
    ink = INK[mode]
    axis = {
        "showgrid": True,
        "gridcolor": ink["grid"],
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": ink["axis"],
        "linewidth": 1,
        "ticks": "outside",
        "ticklen": 4,
        "tickcolor": ink["axis"],
        "tickfont": {"color": ink["muted"], "size": 12},
        "title": {"font": {"color": ink["secondary"], "size": 13}},
        "automargin": True,
    }
    return {
        "height": height,
        "paper_bgcolor": ink["surface"],
        "plot_bgcolor": ink["surface"],
        "font": {"family": FONT, "color": ink["secondary"], "size": 13},
        "margin": {"l": 64, "r": 28, "t": 16, "b": 52},
        "xaxis": dict(axis),
        "yaxis": dict(axis),
        "hovermode": "x unified",
        "hoverlabel": {
            "bgcolor": ink["surface"],
            "bordercolor": ink["axis"],
            "font": {"family": FONT, "color": ink["primary"], "size": 12},
        },
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
            "font": {"color": ink["secondary"], "size": 12},
            "bgcolor": "rgba(0,0,0,0)",
            "itemsizing": "constant",
        },
        "colorway": CATEGORICAL_LIGHT if mode == "light" else CATEGORICAL_DARK,
    }


def theme_payload() -> dict:
    """Everything the page's JS toggle needs to restyle a rendered figure."""
    return {
        "light": {
            "categorical": CATEGORICAL_LIGHT,
            "ordinal": ORDINAL_LIGHT,
            "diverging": DIVERGING_LIGHT,
            "muted": MUTED_MARK_LIGHT,
            "ink": INK["light"],
        },
        "dark": {
            "categorical": CATEGORICAL_DARK,
            "ordinal": ORDINAL_DARK,
            "diverging": DIVERGING_DARK,
            "muted": MUTED_MARK_DARK,
            "ink": INK["dark"],
        },
    }
