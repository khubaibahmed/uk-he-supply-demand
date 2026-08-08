"""The figures.

Each builder returns a :class:`Panel` -- the figure plus the exact rows behind
it, so the dashboard can ship a table view alongside every chart rather than
leaving values reachable only through a tooltip.

Two rules run through all of it. Measures on different scales are indexed to a
common base rather than given a second y-axis, and a discipline's colour comes
from :mod:`ukhe.theme` rather than from its position in the frame.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import BASE_YEAR
from .taxonomy import BY_KEY, COMPARATOR_KEYS
from .theme import (
    DISCIPLINE_SLOTS,
    MEASURE_SLOTS,
    TEACHER_SUBJECT_SLOTS,
    base_layout,
    colour,
    muted_mark,
    ordinal,
)

FOCUS_FOUR = ["computing", "physical_sciences", "engineering", "medicine"]
TEACHER_SUBJECTS = ["Computing", "Physics", "Chemistry", "Mathematics", "Biology", "English"]
SHORTAGE_SUBJECTS = ["Computing", "Physics", "Chemistry", "Mathematics"]


@dataclass
class Panel:
    key: str
    tab: str
    title: str
    question: str
    figure: go.Figure
    table: pd.DataFrame
    note: str = ""
    table_formats: dict[str, str] = field(default_factory=dict)


def _label(key: str) -> str:
    return BY_KEY[key].label


def _apply(fig: go.Figure, height: int = 430, **overrides) -> go.Figure:
    layout = base_layout(height=height)
    layout.update(overrides)
    fig.update_layout(**layout)
    return fig


def _faceted(fig: go.Figure, height: int) -> go.Figure:
    """Layout for a subplot grid.

    Subplot titles are annotations sitting just above the first row, so the
    legend has to clear them -- at the default y it lands straight on top of
    the first facet's title.
    """
    _apply(fig, height=height)
    fig.update_layout(
        margin={"l": 64, "r": 28, "t": 74, "b": 52},
        legend={
            "orientation": "h", "yanchor": "bottom", "y": 1.055,
            "xanchor": "left", "x": 0, "font": {"color": "#52514e", "size": 12},
            "bgcolor": "rgba(0,0,0,0)", "itemsizing": "constant",
        },
    )
    for annotation in fig.layout.annotations:
        annotation.font.update(size=13, color="#0b0b0b")
    return fig


def _line(x, y, name, slot, dash=None, width=2, hovertemplate=None, **kwargs):
    return go.Scatter(
        x=x,
        y=y,
        name=name,
        mode="lines+markers",
        line={"color": colour(slot), "width": width, "dash": dash},
        marker={"size": 8, "color": colour(slot),
                "line": {"width": 2, "color": "rgba(252,252,251,1)"}},
        meta={"slot": slot},
        hovertemplate=hovertemplate,
        **kwargs,
    )


def _year_axis(fig: go.Figure, values, row=None, col=None) -> None:
    kwargs = {"tickmode": "array", "tickvals": list(values),
              "ticktext": [str(v) for v in values]}
    if row is None:
        fig.update_xaxes(**kwargs)
    else:
        fig.update_xaxes(row=row, col=col, **kwargs)


# --------------------------------------------------------------------------
# Overview
# --------------------------------------------------------------------------

def entrant_index(demand_supply: pd.DataFrame) -> Panel:
    frame = demand_supply[demand_supply["group_key"].isin(COMPARATOR_KEYS)]
    years = sorted(frame["year"].unique())

    fig = go.Figure()
    for key in COMPARATOR_KEYS:
        sub = frame[frame["group_key"].eq(key)].sort_values("year")
        fig.add_trace(
            _line(
                sub["year"], sub["acceptances_index"].round(1), _label(key),
                DISCIPLINE_SLOTS[key],
                hovertemplate="%{fullData.name}: %{y:.1f}<extra></extra>",
            )
        )
    fig.add_hline(y=100, line={"color": "#c3c2b7", "width": 1})
    _apply(fig, height=460)
    fig.update_yaxes(title_text=f"Entrants, {BASE_YEAR} = 100")
    _year_axis(fig, years)

    table = frame.pivot_table(
        index="year", columns="group_label", values="acceptances"
    ).astype("Int64")
    return Panel(
        key="entrant_index",
        tab="overview",
        title=f"Entrants by discipline, indexed to {BASE_YEAR}",
        question="Which disciplines actually grew their intake after the pandemic?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Accepted applicants at the end of each UCAS cycle, all domiciles. "
            "Indexing puts eight series of very different size on one axis; the "
            "table below carries the underlying counts."
        ),
    )


def pandemic_gap(covid: pd.DataFrame) -> Panel:
    frame = covid[covid["group_key"].isin(COMPARATOR_KEYS)].copy()
    frame = frame.sort_values("application_growth_to_peak")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=frame["group_label"],
            x=(frame["application_growth_to_peak"] * 100).round(1),
            name="Applications",
            orientation="h",
            marker={"color": colour(MEASURE_SLOTS["applications"])},
            meta={"slot": MEASURE_SLOTS["applications"]},
            hovertemplate="Applications %{x:+.1f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=frame["group_label"],
            x=(frame["acceptance_growth_to_peak"] * 100).round(1),
            name="Entrants",
            orientation="h",
            marker={"color": colour(MEASURE_SLOTS["acceptances"])},
            meta={"slot": MEASURE_SLOTS["acceptances"]},
            hovertemplate="Entrants %{x:+.1f}%<extra></extra>",
        )
    )
    _apply(fig, height=470, hovermode="y unified", barmode="group", bargap=0.35,
           bargroupgap=0.06)
    fig.update_xaxes(title_text="Change 2019 to 2021 (%)", ticksuffix="%")
    fig.update_yaxes(showgrid=False)

    table = frame[[
        "group_label", "applications_2019", "applications_peak",
        "acceptances_2019", "acceptances_peak",
        "application_growth_to_peak", "acceptance_growth_to_peak",
        "supply_led_gap_peak",
    ]].copy()
    return Panel(
        key="pandemic_gap",
        tab="overview",
        title="Demand rose faster than intake in every discipline, 2019 to 2021",
        question="Did the 2021 cycle put more people into these subjects, or just more applicants?",
        figure=fig,
        table=table,
        note=(
            "2020 and 2021 entry was awarded on centre- and teacher-assessed "
            "grades. Applications climbed hard in medicine and nursing, but "
            "intake could not follow: every bar pair shows applications ahead "
            "of entrants, medicine by 12 percentage points."
        ),
        table_formats={
            "application_growth_to_peak": "pct",
            "acceptance_growth_to_peak": "pct",
            "supply_led_gap_peak": "pct",
        },
    )


# --------------------------------------------------------------------------
# Demand and supply
# --------------------------------------------------------------------------

def demand_supply_facets(demand_supply: pd.DataFrame) -> Panel:
    titles = [_label(k) for k in FOCUS_FOUR]
    fig = make_subplots(
        rows=2, cols=2, subplot_titles=titles,
        vertical_spacing=0.16, horizontal_spacing=0.09,
    )
    years = sorted(demand_supply["year"].unique())

    for i, key in enumerate(FOCUS_FOUR):
        row, col = divmod(i, 2)
        row, col = row + 1, col + 1
        sub = demand_supply[demand_supply["group_key"].eq(key)].sort_values("year")
        for measure, label in (("applications", "Applications"),
                               ("acceptances", "Entrants")):
            fig.add_trace(
                _line(
                    sub["year"], sub[f"{measure}_index"].round(1), label,
                    MEASURE_SLOTS[measure], legendgroup=measure,
                    showlegend=(i == 0),
                    hovertemplate="%{fullData.name}: %{y:.1f}<extra></extra>",
                ),
                row=row, col=col,
            )
        fig.add_hline(y=100, line={"color": "#c3c2b7", "width": 1}, row=row, col=col)
        _year_axis(fig, years, row=row, col=col)

    _faceted(fig, height=640)
    fig.update_yaxes(title_text=f"{BASE_YEAR} = 100", col=1)

    table = demand_supply[demand_supply["group_key"].isin(FOCUS_FOUR)][
        ["group_label", "year", "applications", "offers", "acceptances"]
    ]
    return Panel(
        key="demand_supply_facets",
        tab="demand",
        title="Applications against entrants, four disciplines",
        question="Where has demand run away from the number of places?",
        figure=fig,
        table=table,
        note=(
            "Both series are indexed so they share one axis -- applications run "
            "in the hundreds of thousands, entrants in the tens. A widening gap "
            "means more people are chasing an intake that has not moved."
        ),
    )


def offer_rate(demand_supply: pd.DataFrame) -> Panel:
    frame = demand_supply[demand_supply["group_key"].isin(COMPARATOR_KEYS)]
    years = sorted(frame["year"].unique())

    fig = go.Figure()
    for key in COMPARATOR_KEYS:
        sub = frame[frame["group_key"].eq(key)].sort_values("year")
        fig.add_trace(
            _line(
                sub["year"], (sub["offer_rate"] * 100).round(1), _label(key),
                DISCIPLINE_SLOTS[key],
                hovertemplate="%{fullData.name}: %{y:.1f}%<extra></extra>",
            )
        )
    _apply(fig, height=460)
    fig.update_yaxes(title_text="Offer rate (%)", ticksuffix="%", rangemode="tozero")
    _year_axis(fig, years)

    table = (frame.pivot_table(index="year", columns="group_label",
                               values="offer_rate") * 100).round(1)
    return Panel(
        key="offer_rate",
        tab="demand",
        title="Offer rate by discipline",
        question="How selective did each subject become?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Main scheme offers as a share of main scheme applications. Medicine "
            "is the outlier in both directions: from 27.5% in 2019 down to 15.4% "
            "in 2022, then back to 32.7% in 2025 as demand fell away and the "
            "expanded intake stayed."
        ),
    )


def competition_ratio(demand_supply: pd.DataFrame) -> Panel:
    frame = demand_supply[demand_supply["group_key"].isin(COMPARATOR_KEYS)]
    years = sorted(frame["year"].unique())

    fig = go.Figure()
    for key in COMPARATOR_KEYS:
        sub = frame[frame["group_key"].eq(key)].sort_values("year")
        fig.add_trace(
            _line(
                sub["year"], sub["applications_per_acceptance"].round(2), _label(key),
                DISCIPLINE_SLOTS[key],
                hovertemplate="%{fullData.name}: %{y:.2f}<extra></extra>",
            )
        )
    _apply(fig, height=460)
    fig.update_yaxes(title_text="Applications per entrant", rangemode="tozero")
    _year_axis(fig, years)

    table = frame.pivot_table(
        index="year", columns="group_label", values="applications_per_acceptance"
    ).round(2)
    return Panel(
        key="competition_ratio",
        tab="demand",
        title="Applications per entrant",
        question="How much competition sat behind each place?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Applicants make up to five choices, so this is a pressure index "
            "rather than a headcount ratio. Medicine peaked at 10.5 applications "
            "per entrant in 2022 and engineering has climbed every year since 2020."
        ),
    )


def detail_lines_chart(detail: pd.DataFrame) -> Panel:
    years = sorted(detail["year"].unique())
    order = ["Computer science", "Software engineering", "Artificial intelligence",
             "Mathematics", "Physics", "Chemistry"]

    fig = go.Figure()
    for slot, label in enumerate(order):
        sub = detail[detail["line_label"].eq(label)].sort_values("year")
        if sub.empty:
            continue
        fig.add_trace(
            _line(sub["year"], sub["acceptances_index"].round(1), label, slot,
                  hovertemplate="%{fullData.name}: %{y:.1f}<extra></extra>")
        )
    fig.add_hline(y=100, line={"color": "#c3c2b7", "width": 1})
    _apply(fig, height=460)
    fig.update_yaxes(title_text=f"Entrants, {BASE_YEAR} = 100")
    _year_axis(fig, years)

    table = detail[detail["line_label"].isin(order)].pivot_table(
        index="year", columns="line_label", values="acceptances"
    ).astype("Int64")
    return Panel(
        key="detail_lines",
        tab="demand",
        title="Inside the headline groups",
        question="Is the STEM story the same at subject-line level?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Broad groups hide divergence. Computing's growth is really "
            "artificial intelligence and software engineering, both from a small "
            "base; computer science itself is up 16%. Within physical sciences, "
            "physics finished 2025 on exactly the number of entrants it had in "
            "2019 and chemistry finished below it. Counts are in the table -- "
            "these lines differ in size by a factor of twelve, so they are "
            "indexed to keep the trajectories comparable."
        ),
    )


# --------------------------------------------------------------------------
# UK and international
# --------------------------------------------------------------------------

def domicile_growth(shares: pd.DataFrame) -> Panel:
    latest = int(shares["year"].max())
    base = shares[shares["year"].eq(BASE_YEAR)].set_index("group_key")
    now = shares[shares["year"].eq(latest)].set_index("group_key")

    rows = []
    for key in COMPARATOR_KEYS:
        rows.append({
            "group_key": key,
            "group_label": _label(key),
            "uk_2019": base.loc[key, "acceptances_uk"],
            "uk_latest": now.loc[key, "acceptances_uk"],
            "intl_2019": base.loc[key, "acceptances_international"],
            "intl_latest": now.loc[key, "acceptances_international"],
        })
    frame = pd.DataFrame(rows)
    frame["uk_change"] = frame["uk_latest"] / frame["uk_2019"] - 1
    frame["intl_change"] = frame["intl_latest"] / frame["intl_2019"] - 1
    frame = frame.sort_values("uk_change")

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=frame["group_label"], x=(frame["uk_change"] * 100).round(1),
        name="UK domiciled", orientation="h",
        marker={"color": colour(0)}, meta={"slot": 0},
        hovertemplate="UK %{x:+.1f}%<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=frame["group_label"], x=(frame["intl_change"] * 100).round(1),
        name="International", orientation="h",
        marker={"color": colour(1)}, meta={"slot": 1},
        hovertemplate="International %{x:+.1f}%<extra></extra>",
    ))
    _apply(fig, height=470, hovermode="y unified", barmode="group", bargap=0.35,
           bargroupgap=0.06)
    fig.update_xaxes(title_text=f"Change in entrants, {BASE_YEAR} to {latest} (%)",
                     ticksuffix="%")
    fig.update_yaxes(showgrid=False)

    return Panel(
        key="domicile_growth",
        tab="domicile",
        title=f"UK against international entrants, {BASE_YEAR} to {latest}",
        question="Which half of the intake actually grew?",
        figure=fig,
        table=frame.drop(columns="group_key"),
        note=(
            "UK domiciled means England, Northern Ireland, Scotland or Wales. "
            "International is EU (excluding UK) plus non-EU. Engineering and "
            "computing grew on both sides; psychology and creative arts lost "
            "international entrants while holding UK numbers roughly flat."
        ),
        table_formats={"uk_change": "pct", "intl_change": "pct"},
    )


def international_share(shares: pd.DataFrame) -> Panel:
    frame = shares[shares["group_key"].isin(COMPARATOR_KEYS)]
    years = sorted(frame["year"].unique())

    fig = go.Figure()
    for key in COMPARATOR_KEYS:
        sub = frame[frame["group_key"].eq(key)].sort_values("year")
        fig.add_trace(
            _line(
                sub["year"],
                (sub["acceptances_international_share"] * 100).round(1),
                _label(key), DISCIPLINE_SLOTS[key],
                hovertemplate="%{fullData.name}: %{y:.1f}%<extra></extra>",
            )
        )
    _apply(fig, height=460)
    fig.update_yaxes(title_text="International share of entrants (%)",
                     ticksuffix="%", rangemode="tozero")
    _year_axis(fig, years)

    table = (frame.pivot_table(index="year", columns="group_label",
                               values="acceptances_international_share") * 100).round(1)
    return Panel(
        key="international_share",
        tab="domicile",
        title="International share of entrants",
        question="How much of each discipline's intake comes from outside the UK?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Every discipline steps down in 2021 -- the first cycle in which EU "
            "applicants paid international fees and lost home student support. "
            "Mathematical sciences and engineering remain the most exposed, at "
            "roughly a quarter and a fifth of intake."
        ),
    )


def eu_split(sector: pd.DataFrame) -> Panel:
    frame = sector[sector["domicile"].isin(["EU (excluding UK)", "Not EU"])]
    years = sorted(frame["year"].unique())
    naming = {"EU (excluding UK)": "EU (excluding UK)", "Not EU": "Non-EU"}

    fig = go.Figure()
    for slot, (domicile, label) in enumerate(naming.items()):
        sub = frame[frame["domicile"].eq(domicile)].sort_values("year")
        fig.add_trace(
            _line(sub["year"], sub["acceptances"], label, slot,
                  hovertemplate="%{fullData.name}: %{y:,}<extra></extra>")
        )
    fig.add_vline(x=2021, line={"color": "#c3c2b7", "width": 1})
    fig.add_annotation(
        x=2021, y=1.0, yref="paper", yanchor="bottom", showarrow=False,
        text="First post-Brexit fee cycle", font={"size": 11, "color": "#898781"},
    )
    _apply(fig, height=430)
    fig.update_yaxes(title_text="Entrants, all subjects", rangemode="tozero",
                     tickformat=",")
    _year_axis(fig, years)

    table = frame.pivot_table(index="year", columns="domicile",
                              values="acceptances").astype("Int64")
    return Panel(
        key="eu_split",
        tab="domicile",
        title="EU and non-EU entrants across the whole sector",
        question="What replaced the EU intake?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Whole-sector context for the subject charts above. EU entrants fell "
            "roughly two thirds after 2020; non-EU entrants grew by more than "
            "that in absolute terms, so the international total held up while its "
            "composition changed completely."
        ),
    )


def international_levels(shares: pd.DataFrame) -> Panel:
    frame = shares[shares["group_key"].isin(COMPARATOR_KEYS)]
    years = sorted(frame["year"].unique())

    fig = go.Figure()
    for key in COMPARATOR_KEYS:
        sub = frame[frame["group_key"].eq(key)].sort_values("year")
        fig.add_trace(
            _line(sub["year"], sub["acceptances_international"], _label(key),
                  DISCIPLINE_SLOTS[key],
                  hovertemplate="%{fullData.name}: %{y:,}<extra></extra>")
        )
    _apply(fig, height=460)
    fig.update_yaxes(title_text="International entrants", rangemode="tozero",
                     tickformat=",")
    _year_axis(fig, years)

    table = frame.pivot_table(index="year", columns="group_label",
                              values="acceptances_international").astype("Int64")
    return Panel(
        key="international_levels",
        tab="domicile",
        title="International entrants by discipline",
        question="Where did international recruitment hold up in absolute terms?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Counts rather than shares. Business and management takes more "
            "international entrants than the other seven disciplines combined, "
            "which is why sector-level international figures track business "
            "recruitment more than STEM."
        ),
    )


# --------------------------------------------------------------------------
# Clearing
# --------------------------------------------------------------------------

def clearing_share_chart(clearing: pd.DataFrame) -> Panel:
    frame = clearing[clearing["group_key"].isin(COMPARATOR_KEYS)]
    years = sorted(frame["year"].unique())

    fig = go.Figure()
    for key in COMPARATOR_KEYS:
        sub = frame[frame["group_key"].eq(key)].sort_values("year")
        fig.add_trace(
            _line(sub["year"], (sub["clearing_share"] * 100).round(1), _label(key),
                  DISCIPLINE_SLOTS[key],
                  hovertemplate="%{fullData.name}: %{y:.1f}%<extra></extra>")
        )
    _apply(fig, height=460)
    fig.update_yaxes(title_text="Entrants placed through Clearing (%)",
                     ticksuffix="%", rangemode="tozero")
    _year_axis(fig, years)

    table = (frame.pivot_table(index="year", columns="group_label",
                               values="clearing_share") * 100).round(1)
    return Panel(
        key="clearing_share",
        tab="clearing",
        title="Share of entrants placed through Clearing",
        question="Which disciplines depend on Clearing to fill their intake?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Clearing here is Main scheme Clearing plus Direct Clearing. The "
            "2021 dip is the assessed-grades effect -- almost everyone met their "
            "conditions, so few places came back to the market. Computing and "
            "nursing have since become more Clearing-dependent, not less."
        ),
    )


def route_composition(routes: pd.DataFrame) -> Panel:
    latest = int(routes["year"].max())
    frame = routes[routes["year"].eq(latest) & routes["group_key"].isin(COMPARATOR_KEYS)]

    totals = frame.groupby("group_key")["acceptances"].sum()
    order = [
        "Firm choice", "Insurance choice", "Clearing", "Extra",
        "Adjustment", "Other main scheme", "Record of Prior Acceptance",
    ]
    present = [r for r in order if r in set(frame["route_bucket"])]

    ranked = sorted(
        COMPARATOR_KEYS,
        key=lambda k: (
            frame[frame["group_key"].eq(k) & frame["route_bucket"].eq("Clearing")]
            ["acceptances"].sum() / totals[k]
        ),
    )

    fig = go.Figure()
    for slot, route in enumerate(present):
        sub = frame[frame["route_bucket"].eq(route)].set_index("group_key")
        values = [
            sub["acceptances"].get(k, 0) / totals[k] * 100 for k in ranked
        ]
        fig.add_trace(go.Bar(
            y=[_label(k) for k in ranked],
            x=[round(v, 1) for v in values],
            name=route, orientation="h",
            marker={"color": colour(slot),
                    "line": {"width": 2, "color": "#fcfcfb"}},
            meta={"slot": slot},
            hovertemplate=f"{route}: %{{x:.1f}}%<extra></extra>",
        ))
    _apply(fig, height=470, barmode="stack", hovermode="y unified", bargap=0.35)
    fig.update_xaxes(title_text=f"Share of {latest} entrants (%)", ticksuffix="%",
                     range=[0, 100])
    fig.update_yaxes(showgrid=False)

    table = frame.pivot_table(index="group_label", columns="route_bucket",
                              values="acceptances").astype("Int64")
    return Panel(
        key="route_composition",
        tab="clearing",
        title=f"How entrants arrived, {latest} cycle",
        question="What does the whole entry route mix look like, not just Clearing?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Firm choice dominates everywhere, but the tail differs: medicine is "
            "almost entirely firm and insurance, while roughly a sixth of "
            "computing, engineering and nursing entrants arrive through Clearing."
        ),
    )


def clearing_by_cycle(clearing: pd.DataFrame) -> Panel:
    years = [BASE_YEAR, 2021, int(clearing["year"].max())]
    frame = clearing[
        clearing["group_key"].isin(COMPARATOR_KEYS) & clearing["year"].isin(years)
    ]

    # The three cycles are an ordered set, not three unrelated categories, so
    # they take the ordinal ramp rather than three categorical hues.
    fig = go.Figure()
    for step, year in enumerate(years):
        sub = frame[frame["year"].eq(year)].set_index("group_key")
        fig.add_trace(go.Bar(
            x=[_label(k) for k in COMPARATOR_KEYS],
            y=[round(sub["clearing_share"].get(k, float("nan")) * 100, 1)
               for k in COMPARATOR_KEYS],
            name=str(year),
            marker={"color": ordinal(step)}, meta={"ramp": "ordinal", "step": step},
            hovertemplate=f"{year}: %{{y:.1f}}%<extra></extra>",
        ))
    _apply(fig, height=450, barmode="group", bargap=0.3, bargroupgap=0.06)
    fig.update_yaxes(title_text="Entrants through Clearing (%)", ticksuffix="%")
    fig.update_xaxes(tickangle=-30)

    table = (frame.pivot_table(index="group_label", columns="year",
                               values="clearing_share") * 100).round(1)
    return Panel(
        key="clearing_by_cycle",
        tab="clearing",
        title="Clearing dependence before, during and after the assessed-grade years",
        question="Did Clearing go back to where it was?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "2021 is the anomaly, not the trend. By 2025 most disciplines are "
            "back at or above their 2019 Clearing share, and nursing and "
            "midwifery is four percentage points above it."
        ),
    )


# --------------------------------------------------------------------------
# Teacher supply
# --------------------------------------------------------------------------

def itt_target_chart(itt: pd.DataFrame) -> Panel:
    frame = itt[itt["subject"].isin(TEACHER_SUBJECTS) & (itt["academic_year_start"] >= 2015)]
    years = sorted(frame["academic_year"].unique())

    fig = go.Figure()
    for subject in TEACHER_SUBJECTS:
        sub = frame[frame["subject"].eq(subject)].sort_values("academic_year_start")
        fig.add_trace(
            _line(sub["academic_year"], sub["pct_of_target"], subject,
                  TEACHER_SUBJECT_SLOTS[subject],
                  hovertemplate="%{fullData.name}: %{y:.0f}%<extra></extra>")
        )
    fig.add_hline(y=100, line={"color": "#c3c2b7", "width": 1})
    fig.add_annotation(
        x=years[0], y=100, yanchor="bottom", xanchor="left", showarrow=False,
        text="Target met", font={"size": 11, "color": "#898781"},
    )
    _apply(fig, height=470)
    fig.update_yaxes(title_text="Postgraduate ITT entrants as % of target",
                     ticksuffix="%", rangemode="tozero")
    fig.update_xaxes(tickangle=-45)

    table = frame.pivot_table(index="academic_year", columns="subject",
                              values="pct_of_target")
    return Panel(
        key="itt_target",
        tab="teaching",
        title="Postgraduate teacher training recruitment against target",
        question="Are enough people training to teach these subjects?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "England, postgraduate ITT. Physics has missed its target in every "
            "year shown, bottoming out at 16% in 2022/23. Recruitment recovered "
            "sharply in 2025/26 -- but the target itself fell from 2,530 in "
            "2021/22 to 1,410, and from 2025/26 self-funded trainees count on "
            "both sides of the ratio for the first time. Read the next chart "
            "for the levels."
        ),
    )


def itt_levels(itt: pd.DataFrame) -> Panel:
    subjects = ["Computing", "Physics", "Chemistry", "Mathematics"]
    frame = itt[itt["subject"].isin(subjects) & (itt["academic_year_start"] >= 2015)]

    fig = make_subplots(rows=2, cols=2, subplot_titles=subjects,
                        vertical_spacing=0.17, horizontal_spacing=0.09)
    for i, subject in enumerate(subjects):
        row, col = divmod(i, 2)
        row, col = row + 1, col + 1
        sub = frame[frame["subject"].eq(subject)].sort_values("academic_year_start")
        fig.add_trace(go.Bar(
            x=sub["academic_year"], y=sub["postgraduate_entrants"],
            name="Entrants", legendgroup="entrants", showlegend=(i == 0),
            marker={"color": colour(0)}, meta={"slot": 0},
            hovertemplate="Entrants: %{y:,}<extra></extra>",
        ), row=row, col=col)
        fig.add_trace(go.Scatter(
            x=sub["academic_year"], y=sub["target"], name="Target",
            legendgroup="target", showlegend=(i == 0), mode="lines+markers",
            line={"color": colour(1), "width": 2},
            marker={"size": 7, "color": colour(1),
                    "line": {"width": 2, "color": "#fcfcfb"}},
            meta={"slot": 1},
            hovertemplate="Target: %{y:,}<extra></extra>",
        ), row=row, col=col)

    _faceted(fig, height=640)
    fig.update_layout(barmode="overlay")
    fig.update_yaxes(rangemode="tozero", tickformat=",")
    fig.update_yaxes(title_text="Trainees", col=1)
    fig.update_xaxes(tickangle=-45, tickfont={"size": 10})

    table = frame[["subject", "academic_year", "postgraduate_entrants", "target",
                   "pct_of_target", "self_funded_entrants"]]
    return Panel(
        key="itt_levels",
        tab="teaching",
        title="Trainees and targets, in people",
        question="How much of the recovery is recruitment and how much is a lower bar?",
        figure=fig,
        table=table,
        note=(
            "The same data as percentages, in levels. Both halves matter: "
            "physics recruitment did roughly double between 2023/24 and 2025/26, "
            "and the target it is measured against also fell by almost half from "
            "its 2021/22 peak."
        ),
    )


def itt_shortfall(summary: pd.DataFrame) -> Panel:
    exclude = {"Total", "Secondary", "Primary", "Total Science", "Other"}
    frame = summary[~summary["subject"].isin(exclude)].copy()
    frame = frame.sort_values("pct_of_target_overall")

    # One measure, so one colour. The four subjects the brief is about are
    # emphasised and everything else recedes -- hue is carrying "is this one of
    # the subjects in question", not the value, which the bar length already has.
    shortage = set(SHORTAGE_SUBJECTS)
    is_shortage = frame["subject"].isin(shortage)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=frame.loc[~is_shortage, "subject"],
        x=frame.loc[~is_shortage, "cumulative_shortfall"].round(0),
        orientation="h", name="Other subjects",
        marker={"color": muted_mark()}, meta={"ramp": "muted"},
        hovertemplate="%{y}: %{x:+,.0f} trainees<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=frame.loc[is_shortage, "subject"],
        x=frame.loc[is_shortage, "cumulative_shortfall"].round(0),
        orientation="h", name="Shortage subjects",
        marker={"color": colour(0)}, meta={"slot": 0},
        hovertemplate="%{y}: %{x:+,.0f} trainees<extra></extra>",
    ))
    _apply(fig, height=520, hovermode="closest", barmode="relative",
           bargap=0.35)
    fig.update_yaxes(categoryorder="array",
                     categoryarray=list(frame["subject"]))
    fig.update_xaxes(title_text="Cumulative trainees below target, 2019/20 to 2025/26",
                     tickformat=",")
    fig.update_yaxes(showgrid=False)

    return Panel(
        key="itt_shortfall",
        tab="teaching",
        title="Seven years of missed teacher training targets",
        question="How big is the accumulated gap, subject by subject?",
        figure=fig,
        table=frame,
        note=(
            "Target minus entrants, summed across 2019/20 to 2025/26. Physics is "
            "short by roughly 10,000 trainees over seven years and has recruited "
            "30% of its cumulative target; computing has recruited 54%. Negative "
            "bars are subjects that over-recruited."
        ),
        table_formats={"pct_of_target_overall": "one_dp"},
    )


def vacancy_rates(vacancies: pd.DataFrame) -> Panel:
    subjects = ["Computer Science", "Physics", "Chemistry", "Mathematics",
                "Biology", "English"]
    frame = vacancies[
        vacancies["subject"].isin(subjects) & (vacancies["academic_year_start"] >= 2015)
    ]
    years = sorted(frame["academic_year"].unique())

    fig = go.Figure()
    for subject in subjects:
        sub = frame[frame["subject"].eq(subject)].sort_values("academic_year_start")
        fig.add_trace(
            _line(sub["academic_year"], sub["vacancy_rate"], subject,
                  TEACHER_SUBJECT_SLOTS[subject],
                  hovertemplate="%{fullData.name}: %{y:.1f}%<extra></extra>")
        )
    _apply(fig, height=450)
    fig.update_yaxes(title_text="Vacancy rate (%)", ticksuffix="%", rangemode="tozero")
    fig.update_xaxes(tickangle=-45)

    table = frame.pivot_table(index="academic_year", columns="subject",
                              values="vacancy_rate")
    return Panel(
        key="vacancy_rates",
        tab="teaching",
        title="Secondary teacher vacancy rate by subject",
        question="Is the training shortfall showing up as unfilled posts?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "England, vacant classroom teacher posts as a share of posts in that "
            "subject. There is no 2020/21 collection. Vacancies peaked in "
            "2023/24 and have since fallen back, which is the same turn the "
            "training numbers took."
        ),
    )


def out_of_field(frame: pd.DataFrame) -> Panel:
    subjects = ["Computer Science", "Physics", "Chemistry", "Mathematics",
                "Biology", "English"]
    sub_all = frame[
        frame["subject"].isin(subjects) & (frame["academic_year_start"] >= 2015)
    ]
    years = sorted(sub_all["academic_year"].unique())

    fig = go.Figure()
    for subject in subjects:
        sub = sub_all[sub_all["subject"].eq(subject)].sort_values("academic_year_start")
        fig.add_trace(
            _line(sub["academic_year"], sub["pct_hours_out_of_field"], subject,
                  TEACHER_SUBJECT_SLOTS[subject],
                  hovertemplate="%{fullData.name}: %{y:.1f}%<extra></extra>")
        )
    _apply(fig, height=450)
    fig.update_yaxes(title_text="Hours taught without a relevant qualification (%)",
                     ticksuffix="%", rangemode="tozero")
    fig.update_xaxes(tickangle=-45)

    table = sub_all.pivot_table(index="academic_year", columns="subject",
                                values="pct_hours_out_of_field")
    return Panel(
        key="out_of_field",
        tab="teaching",
        title="Lessons taught by someone qualified in another subject",
        question="What does the shortfall look like from inside a classroom?",
        figure=fig,
        table=table.reset_index(),
        note=(
            "Share of taught hours in years 7 to 13 delivered by a qualified "
            "teacher whose highest relevant qualification in that subject is "
            "below A level. Physics sits near 28% and computing near 18%, both "
            "drifting up -- the shortfall does not appear as empty classrooms, "
            "it appears here."
        ),
    )


# --------------------------------------------------------------------------

def build_all(data: dict[str, pd.DataFrame]) -> list[Panel]:
    return [
        entrant_index(data["subject_demand_supply"]),
        pandemic_gap(data["covid_effect"]),
        demand_supply_facets(data["subject_demand_supply"]),
        offer_rate(data["subject_demand_supply"]),
        competition_ratio(data["subject_demand_supply"]),
        detail_lines_chart(data["subject_detail_lines"]),
        domicile_growth(data["subject_domicile_shares"]),
        international_share(data["subject_domicile_shares"]),
        international_levels(data["subject_domicile_shares"]),
        eu_split(data["sector_by_domicile"]),
        clearing_share_chart(data["subject_clearing_share"]),
        route_composition(data["subject_by_route"]),
        clearing_by_cycle(data["subject_clearing_share"]),
        itt_target_chart(data["itt_recruitment"]),
        itt_levels(data["itt_recruitment"]),
        itt_shortfall(data["itt_gap_summary"]),
        vacancy_rates(data["secondary_vacancies"]),
        out_of_field(data["out_of_field_teaching"]),
    ]
