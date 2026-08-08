"""Project paths and a few analysis-wide constants."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data"
RAW = DATA / "raw"
RAW_UCAS = RAW / "ucas"
RAW_DFE = RAW / "dfe"
PROCESSED = DATA / "processed"
DOCS = ROOT / "docs"

# The UCAS end of cycle resources restate the whole time series in every
# release, so the analysis runs off the latest one. Earlier releases are still
# fetched -- they are what lets us check that a year has not been revised out
# from under a conclusion.
REFERENCE_CYCLE = 2025

# 2019 is the last pre-pandemic cycle and the base year for every index.
BASE_YEAR = 2019

# The cycles the dashboard reports on.
CYCLES = list(range(2019, REFERENCE_CYCLE + 1))

# UCAS counts are rounded to the nearest 5 before publication, so a total
# assembled from many cells carries a little noise. Anything derived from
# fewer than this many entrants is not worth plotting as a rate.
MIN_BASE_FOR_RATE = 100


def ensure_dirs() -> None:
    """Create the output directories the pipeline writes into."""
    for path in (RAW_UCAS, RAW_DFE, PROCESSED, DOCS):
        path.mkdir(parents=True, exist_ok=True)
