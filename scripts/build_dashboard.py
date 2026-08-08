"""Render docs/index.html from the processed datasets.

    python scripts/build_dashboard.py

Reads only data/processed, so the page can be rebuilt without the raw archives.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ukhe import charts, dashboard  # noqa: E402
from ukhe.config import DOCS, PROCESSED, ensure_dirs  # noqa: E402

DATASETS = [
    "subject_demand_supply",
    "subject_by_domicile",
    "subject_domicile_shares",
    "subject_detail_lines",
    "sector_by_domicile",
    "subject_by_route",
    "subject_clearing_share",
    "clearing_by_domicile",
    "covid_effect",
    "itt_recruitment",
    "itt_gap_summary",
    "secondary_vacancies",
    "out_of_field_teaching",
    "subject_definitions",
]


def load() -> dict[str, pd.DataFrame]:
    data = {}
    for name in DATASETS:
        path = PROCESSED / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(
                f"{path.name} missing. Run `python scripts/build_datasets.py` first."
            )
        data[name] = pd.read_csv(path)
    return data


def main() -> int:
    ensure_dirs()
    data = load()

    panels = charts.build_all(data)
    print(f"built {len(panels)} panels")

    html = dashboard.render(panels, data)
    target = DOCS / "index.html"
    target.write_text(html, encoding="utf-8")
    print(f"wrote {target} ({target.stat().st_size / 1024:.0f} KB)")

    # GitHub Pages runs Jekyll by default, which would swallow any path that
    # starts with an underscore. Nothing here does, but the marker keeps a
    # future asset from disappearing silently.
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
