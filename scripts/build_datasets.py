"""Build the tidy analysis datasets in data/processed.

Reads only from data/raw, so it runs offline once fetch_data.py has been.
Every output is small enough to be versioned, which is what makes the charts
reviewable without a 1 GB download.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ukhe import dfe, metrics, taxonomy, ucas  # noqa: E402
from ukhe.config import PROCESSED, ensure_dirs  # noqa: E402


def _label(panel: pd.DataFrame) -> pd.DataFrame:
    """Attach the human-readable group name and family."""
    out = panel.copy()
    out["group_label"] = out["group_key"].map(lambda k: taxonomy.BY_KEY[k].label)
    out["family"] = out["group_key"].map(lambda k: taxonomy.BY_KEY[k].family)
    return out


def write(frame: pd.DataFrame, name: str) -> None:
    path = PROCESSED / name
    frame.to_csv(path, index=False)
    print(f"  {name:<38} {len(frame):>7,} rows  {path.stat().st_size / 1024:>7.0f} KB")


def main() -> int:
    ensure_dirs()

    print("reading UCAS applications/offers and acceptances")
    apps_offers = ucas.load_applications_offers()
    acceptances = ucas.load_acceptances()

    print("building subject demand/supply panel")
    demand_supply = metrics.add_rates(
        ucas.subject_demand_supply(apps_offers, acceptances)
    )
    demand_supply = metrics.index_to_base(
        demand_supply, ["applications", "offers", "acceptances"], ["group_key"]
    )
    write(_label(demand_supply), "subject_demand_supply.csv")

    print("building UK vs international panel")
    by_domicile = ucas.subject_by_domicile(apps_offers, acceptances)
    write(_label(by_domicile), "subject_by_domicile.csv")
    write(_label(metrics.domicile_shares(by_domicile)), "subject_domicile_shares.csv")

    print("building detail lines")
    detail = metrics.index_to_base(
        ucas.detail_lines(apps_offers, acceptances),
        ["applications", "acceptances"],
        ["line_key"],
    )
    write(detail, "subject_detail_lines.csv")

    print("building sector domicile context")
    write(ucas.sector_by_domicile(), "sector_by_domicile.csv")

    print("reading UCAS acceptance routes (large file, chunked)")
    routes = ucas.load_routes()
    by_route = ucas.subject_by_route(routes)
    write(_label(by_route), "subject_by_route.csv")
    write(_label(metrics.clearing_share(by_route)), "subject_clearing_share.csv")
    write(_label(ucas.clearing_by_domicile(routes)), "clearing_by_domicile.csv")
    del routes

    print("building pandemic-cycle comparison")
    write(_label(metrics.covid_effect(demand_supply)), "covid_effect.csv")

    print("building DfE teacher supply panels")
    itt = dfe.itt_recruitment()
    write(itt, "itt_recruitment.csv")
    write(metrics.itt_gap_summary(itt), "itt_gap_summary.csv")
    write(dfe.secondary_vacancies(), "secondary_vacancies.csv")
    write(dfe.out_of_field_teaching(), "out_of_field_teaching.csv")

    print("writing taxonomy definitions")
    write(taxonomy.definitions_table(), "subject_definitions.csv")

    print("\ndone")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
