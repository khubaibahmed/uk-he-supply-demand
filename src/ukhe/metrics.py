"""Derived measures.

Kept apart from the loaders so the definition of, say, "competition ratio" sits
in exactly one place and the charts cannot quietly disagree with the CSVs.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import BASE_YEAR, MIN_BASE_FOR_RATE


def add_rates(panel: pd.DataFrame) -> pd.DataFrame:
    """Offer rate, competition ratio and conversion, on a demand/supply panel."""
    out = panel.copy()

    out["offer_rate"] = np.where(
        out["applications"] >= MIN_BASE_FOR_RATE,
        out["offers"] / out["applications"],
        np.nan,
    )
    # Applications per entrant. The plain-English version of "how hard was it
    # to get in": 8.0 means eight course choices were made for every person who
    # ended up on one.
    out["applications_per_acceptance"] = np.where(
        out["acceptances"] >= MIN_BASE_FOR_RATE / 2,
        out["applications"] / out["acceptances"],
        np.nan,
    )
    out["offers_per_acceptance"] = np.where(
        out["acceptances"] >= MIN_BASE_FOR_RATE / 2,
        out["offers"] / out["acceptances"],
        np.nan,
    )
    return out


def index_to_base(
    panel: pd.DataFrame,
    value_cols: list[str],
    group_cols: list[str],
    year_col: str = "year",
    base_year: int = BASE_YEAR,
) -> pd.DataFrame:
    """Rescale each series so ``base_year`` reads 100.

    Two measures on different scales (applications in the hundreds of
    thousands, acceptances in the tens) belong on one axis only once they are
    indexed. This is what lets the growth chart avoid a second y-axis.
    """
    out = panel.copy()
    base = out[out[year_col] == base_year].set_index(group_cols)

    for column in value_cols:
        denominator = out.set_index(group_cols).index.map(base[column])
        denominator = pd.Series(denominator, index=out.index).astype(float)
        out[f"{column}_index"] = np.where(
            denominator > 0, out[column] / denominator * 100.0, np.nan
        )
    return out


def domicile_shares(panel: pd.DataFrame) -> pd.DataFrame:
    """UK vs international totals and the international share, per group-year."""
    grouped = panel.groupby(
        ["group_key", "year", "domicile_group"], as_index=False
    )[["applications", "offers", "acceptances"]].sum()

    wide = grouped.pivot_table(
        index=["group_key", "year"],
        columns="domicile_group",
        values=["applications", "acceptances"],
        fill_value=0,
    )
    wide.columns = [f"{measure}_{dom.lower()}" for measure, dom in wide.columns]
    wide = wide.reset_index()

    for measure in ("applications", "acceptances"):
        uk = wide.get(f"{measure}_uk", 0)
        intl = wide.get(f"{measure}_international", 0)
        total = uk + intl
        wide[f"{measure}_total"] = total
        wide[f"{measure}_international_share"] = np.where(
            total >= MIN_BASE_FOR_RATE, intl / total, np.nan
        )
    return wide


def clearing_share(routes: pd.DataFrame) -> pd.DataFrame:
    """Share of a group's entrants who arrived through Clearing."""
    totals = routes.groupby(["group_key", "year"], as_index=False)["acceptances"].sum()
    totals = totals.rename(columns={"acceptances": "total_acceptances"})

    clearing = routes[routes["route_bucket"].eq("Clearing")].groupby(
        ["group_key", "year"], as_index=False
    )["acceptances"].sum()
    clearing = clearing.rename(columns={"acceptances": "clearing_acceptances"})

    out = totals.merge(clearing, on=["group_key", "year"], how="left")
    out["clearing_acceptances"] = out["clearing_acceptances"].fillna(0)
    out["clearing_share"] = np.where(
        out["total_acceptances"] >= MIN_BASE_FOR_RATE,
        out["clearing_acceptances"] / out["total_acceptances"],
        np.nan,
    )
    return out


def covid_effect(panel: pd.DataFrame, peak_year: int = 2021) -> pd.DataFrame:
    """How far each group moved between 2019, the pandemic peak and the latest cycle.

    The 2020 and 2021 cycles were awarded on centre- and teacher-assessed
    grades. Grades rose, so conditional offers converted at rates the sector had
    never planned for, and the intake in the most selective subjects moved in a
    way that had nothing to do with demand. This table isolates that.
    """
    latest_year = int(panel["year"].max())
    frames = []
    for label, year in (("2019", 2019), ("peak", peak_year), ("latest", latest_year)):
        sub = panel[panel["year"] == year][
            ["group_key", "applications", "acceptances", "offer_rate"]
        ].copy()
        sub = sub.rename(
            columns={
                "applications": f"applications_{label}",
                "acceptances": f"acceptances_{label}",
                "offer_rate": f"offer_rate_{label}",
            }
        )
        frames.append(sub)

    out = frames[0]
    for frame in frames[1:]:
        out = out.merge(frame, on="group_key", how="outer")

    out["acceptance_growth_to_peak"] = (
        out["acceptances_peak"] / out["acceptances_2019"] - 1
    )
    out["application_growth_to_peak"] = (
        out["applications_peak"] / out["applications_2019"] - 1
    )
    out["acceptance_growth_to_latest"] = (
        out["acceptances_latest"] / out["acceptances_2019"] - 1
    )
    out["application_growth_to_latest"] = (
        out["applications_latest"] / out["applications_2019"] - 1
    )
    # Positive means entrant numbers grew faster than the demand for places --
    # the sector let more people in than the application growth alone implies.
    out["supply_led_gap_peak"] = (
        out["acceptance_growth_to_peak"] - out["application_growth_to_peak"]
    )
    out["supply_led_gap_latest"] = (
        out["acceptance_growth_to_latest"] - out["application_growth_to_latest"]
    )
    out["peak_year"] = peak_year
    out["latest_year"] = latest_year
    return out


def itt_gap_summary(itt: pd.DataFrame) -> pd.DataFrame:
    """Cumulative postgraduate ITT shortfall by subject since 2019/20."""
    recent = itt[itt["academic_year_start"] >= 2019]
    out = recent.groupby("subject", as_index=False).agg(
        cumulative_shortfall=("shortfall", "sum"),
        cumulative_target=("target", "sum"),
        cumulative_entrants=("postgraduate_entrants", "sum"),
        years=("academic_year_start", "nunique"),
        worst_pct_of_target=("pct_of_target", "min"),
        latest_pct_of_target=("pct_of_target", "last"),
    )
    out["pct_of_target_overall"] = (
        out["cumulative_entrants"] / out["cumulative_target"] * 100
    )
    return out.sort_values("pct_of_target_overall", ignore_index=True)
