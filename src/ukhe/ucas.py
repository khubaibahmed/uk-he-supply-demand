"""Turn the UCAS end of cycle CSVs into tidy analysis panels.

The published files are fully crossed: every dimension carries an explicit
"All" level, and the subject dimension carries its own subtotal rows. So the
first thing every loader does is pin the dimensions it is *not* using to "All",
which both gives the right answer and cuts a 900k-row file to a few thousand.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import RAW, REFERENCE_CYCLE
from .taxonomy import DETAIL_LINES, assign_groups, extract_code

EXTRACTED = RAW / "extracted" / "ucas_eoc_2025"

APPS_OFFERS = f"UCAS end of cycle {REFERENCE_CYCLE} - Subject group (HECoS) applications offers.csv"
ACCEPTANCES = f"UCAS end of cycle {REFERENCE_CYCLE} - Subject group (HECoS) acceptances.csv"
ROUTES = f"UCAS end of cycle {REFERENCE_CYCLE} - Subject group (HECoS) acceptance route.csv"
DOM_ACCEPT = f"UCAS end of cycle {REFERENCE_CYCLE} - Domicile applicants acceptances.csv"

CAH1 = "Subject group HECoS CAH1"
CAH3 = "Subject group HECoS CAH3"

# UCAS domicile levels, mapped to the split the analysis reports on.
UK_DOMICILES = ("England", "Northern Ireland", "Scotland", "Wales")
INTERNATIONAL_DOMICILES = ("EU (excluding UK)", "Not EU")
DOMICILE_GROUP = {
    **{d: "UK" for d in UK_DOMICILES},
    **{d: "International" for d in INTERNATIONAL_DOMICILES},
}

# Clearing covers two published routes: applicants who entered Clearing having
# already applied in the main scheme, and Direct Clearing applicants who came
# in without a main scheme application at all.
CLEARING_ROUTES = ("Main scheme Clearing", "Direct Clearing")
ROUTE_BUCKET = {
    "Main scheme firm choice": "Firm choice",
    "Main scheme insurance choice": "Insurance choice",
    "Other main scheme choice": "Other main scheme",
    "Extra": "Extra",
    "Adjustment": "Adjustment",
    "Main scheme Clearing": "Clearing",
    "Direct Clearing": "Clearing",
    "RPA": "Record of Prior Acceptance",
}


def _path(name: str) -> Path:
    path = EXTRACTED / name
    if not path.exists():
        raise FileNotFoundError(
            f"{name} not found. Run `python scripts/fetch_data.py` first."
        )
    return path


def _numeric(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for column in columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def _totals_only(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep the rows where every dimension we are not analysing is 'All'."""
    mask = frame["Age group"].eq("All") & frame["Gender"].eq("All")
    for column in ("Main scheme applicant", "Main scheme application"):
        if column in frame.columns:
            mask &= frame[column].eq("All")
    return frame[mask]


def load_applications_offers() -> pd.DataFrame:
    frame = pd.read_csv(_path(APPS_OFFERS), dtype=str)
    frame = _totals_only(frame)
    return _numeric(frame, ["Main scheme applications", "Main scheme offers"])


def load_acceptances() -> pd.DataFrame:
    frame = pd.read_csv(
        _path(ACCEPTANCES),
        dtype=str,
        usecols=[
            "Year", CAH1, CAH3, "Age group", "Domicile", "Gender",
            "Main scheme applicant", "Main scheme application", "Accepted applicants",
        ],
    )
    frame = _totals_only(frame)
    return _numeric(frame, ["Accepted applicants"])


def load_routes(chunksize: int = 750_000) -> pd.DataFrame:
    """Read the acceptance-route file in chunks.

    This one is ~420 MB because it crosses subject by route by four more
    dimensions. Filtering to the "All" levels as each chunk arrives keeps the
    whole thing inside a few hundred MB of memory.
    """
    keep: list[pd.DataFrame] = []
    reader = pd.read_csv(
        _path(ROUTES),
        dtype=str,
        usecols=[
            "Year", CAH1, CAH3, "Acceptance route", "Age group", "Domicile",
            "Gender", "Main scheme applicant", "Main scheme application",
            "Accepted applicants",
        ],
        chunksize=chunksize,
    )
    for chunk in reader:
        keep.append(_totals_only(chunk))
    frame = pd.concat(keep, ignore_index=True)
    return _numeric(frame, ["Accepted applicants"])


def _tag_domicile(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["domicile_group"] = frame["Domicile"].map(DOMICILE_GROUP)
    return frame


def subject_demand_supply(
    apps_offers: pd.DataFrame, acceptances: pd.DataFrame
) -> pd.DataFrame:
    """Applications, offers and acceptances by analysis group and cycle.

    Reported on the ``Domicile == "All"`` rows, which is UCAS' own total rather
    than a sum of the six domicile levels -- the two differ by a handful of
    entrants because of rounding to the nearest 5.
    """
    demand = assign_groups(
        apps_offers[apps_offers["Domicile"].eq("All")], CAH1, CAH3
    )
    demand = demand.groupby(["group_key", "Year"], as_index=False)[
        ["Main scheme applications", "Main scheme offers"]
    ].sum()

    supply = assign_groups(
        acceptances[acceptances["Domicile"].eq("All")], CAH1, CAH3
    )
    supply = supply.groupby(["group_key", "Year"], as_index=False)[
        "Accepted applicants"
    ].sum()

    panel = demand.merge(supply, on=["group_key", "Year"], how="outer")
    panel = panel.rename(
        columns={
            "Year": "year",
            "Main scheme applications": "applications",
            "Main scheme offers": "offers",
            "Accepted applicants": "acceptances",
        }
    )
    panel["year"] = panel["year"].astype(int)
    return panel.sort_values(["group_key", "year"], ignore_index=True)


def subject_by_domicile(
    apps_offers: pd.DataFrame, acceptances: pd.DataFrame
) -> pd.DataFrame:
    """The same measures split UK-domiciled against international."""
    demand = assign_groups(_tag_domicile(apps_offers), CAH1, CAH3)
    demand = demand[demand["domicile_group"].notna()]
    demand = demand.groupby(
        ["group_key", "Year", "domicile_group", "Domicile"], as_index=False
    )[["Main scheme applications", "Main scheme offers"]].sum()

    supply = assign_groups(_tag_domicile(acceptances), CAH1, CAH3)
    supply = supply[supply["domicile_group"].notna()]
    supply = supply.groupby(
        ["group_key", "Year", "domicile_group", "Domicile"], as_index=False
    )["Accepted applicants"].sum()

    panel = demand.merge(
        supply, on=["group_key", "Year", "domicile_group", "Domicile"], how="outer"
    )
    panel = panel.rename(
        columns={
            "Year": "year",
            "Domicile": "domicile",
            "Main scheme applications": "applications",
            "Main scheme offers": "offers",
            "Accepted applicants": "acceptances",
        }
    )
    panel["year"] = panel["year"].astype(int)
    return panel.sort_values(
        ["group_key", "year", "domicile_group", "domicile"], ignore_index=True
    )


def subject_by_route(routes: pd.DataFrame) -> pd.DataFrame:
    """Acceptances by analysis group, cycle and entry route."""
    frame = routes[
        routes["Domicile"].eq("All") & ~routes["Acceptance route"].eq("All")
    ]
    tagged = assign_groups(frame, CAH1, CAH3)
    tagged["route_bucket"] = tagged["Acceptance route"].map(ROUTE_BUCKET)
    panel = tagged.groupby(
        ["group_key", "Year", "route_bucket"], as_index=False
    )["Accepted applicants"].sum()
    panel = panel.rename(columns={"Year": "year", "Accepted applicants": "acceptances"})
    panel["year"] = panel["year"].astype(int)
    return panel.sort_values(["group_key", "year", "route_bucket"], ignore_index=True)


def clearing_by_domicile(routes: pd.DataFrame) -> pd.DataFrame:
    """Clearing entrants by group and cycle, split UK vs international."""
    frame = routes[routes["Acceptance route"].isin(CLEARING_ROUTES)]
    frame = _tag_domicile(frame)
    frame = frame[frame["domicile_group"].notna()]
    tagged = assign_groups(frame, CAH1, CAH3)
    panel = tagged.groupby(
        ["group_key", "Year", "domicile_group"], as_index=False
    )["Accepted applicants"].sum()
    panel = panel.rename(
        columns={"Year": "year", "Accepted applicants": "clearing_acceptances"}
    )
    panel["year"] = panel["year"].astype(int)
    return panel.sort_values(["group_key", "year", "domicile_group"], ignore_index=True)


def detail_lines(
    apps_offers: pd.DataFrame, acceptances: pd.DataFrame
) -> pd.DataFrame:
    """Individual CAH3 lines the headline groups would otherwise bury."""

    def pick(frame: pd.DataFrame, value_col: str, out_col: str) -> pd.DataFrame:
        sub = frame[frame["Domicile"].eq("All")].copy()
        sub["cah3_code"] = sub[CAH3].map(extract_code)
        sub = sub[sub["cah3_code"].isin(DETAIL_LINES)]
        sub = sub.groupby(["cah3_code", "Year"], as_index=False)[value_col].sum()
        return sub.rename(columns={value_col: out_col})

    demand = pick(apps_offers, "Main scheme applications", "applications")
    offers = pick(apps_offers, "Main scheme offers", "offers")
    supply = pick(acceptances, "Accepted applicants", "acceptances")

    panel = demand.merge(offers, on=["cah3_code", "Year"]).merge(
        supply, on=["cah3_code", "Year"], how="outer"
    )
    panel["line_key"] = panel["cah3_code"].map(lambda c: DETAIL_LINES[c][0])
    panel["line_label"] = panel["cah3_code"].map(lambda c: DETAIL_LINES[c][1])
    panel = panel.rename(columns={"Year": "year"})
    panel["year"] = panel["year"].astype(int)
    return panel.sort_values(["line_key", "year"], ignore_index=True)


def sector_by_domicile() -> pd.DataFrame:
    """Whole-sector acceptances by domicile, for context under the subject cuts."""
    frame = pd.read_csv(_path(DOM_ACCEPT), dtype=str)
    frame = frame[
        frame["Age group"].eq("All")
        & frame["Gender"].eq("All")
        & frame["Main scheme applicant"].eq("All")
        & frame["Main scheme application"].eq("All")
        & frame["Domicile named country"].eq(frame["Domicile"])
        & frame["Domicile UK International"].isin(["UK", "International"])
    ]
    frame = _numeric(frame.copy(), ["Applicants", "Accepted applicants"])
    panel = frame.groupby(
        ["Year", "Domicile UK International", "Domicile"], as_index=False
    )[["Applicants", "Accepted applicants"]].sum()
    panel = panel.rename(
        columns={
            "Year": "year",
            "Domicile UK International": "domicile_group",
            "Domicile": "domicile",
            "Applicants": "applicants",
            "Accepted applicants": "acceptances",
        }
    )
    panel["year"] = panel["year"].astype(int)
    return panel.sort_values(["year", "domicile_group", "domicile"], ignore_index=True)
