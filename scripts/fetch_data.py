"""Download the published source archives into data/raw.

    python scripts/fetch_data.py                 # everything, skipping what we hold
    python scripts/fetch_data.py --list          # show the registry and exit
    python scripts/fetch_data.py ucas_eoc_2025   # one source
    python scripts/fetch_data.py --force         # re-download

About 1 GB in total. data/raw is gitignored -- this script is how you rebuild it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ukhe.fetch import fetch_all  # noqa: E402
from ukhe.sources import SOURCES  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="*", help="source keys to fetch (default: all)")
    parser.add_argument("--force", action="store_true", help="re-download and re-unpack")
    parser.add_argument("--list", action="store_true", help="print the registry")
    args = parser.parse_args()

    if args.list:
        for source in SOURCES:
            print(f"{source.key:<28} {source.publisher}")
            print(f"{'':<28} {source.description}")
            print(f"{'':<28} {source.landing_page}\n")
        return 0

    unknown = set(args.keys) - {s.key for s in SOURCES}
    if unknown:
        parser.error(f"unknown source key(s): {', '.join(sorted(unknown))}")

    fetch_all(keys=args.keys or None, force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
