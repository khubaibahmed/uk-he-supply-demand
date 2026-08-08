"""Download and unpack the source archives.

This is the only module that touches the network. Archives land in
``data/raw/<publisher>/`` and the members the transform layer needs are
unpacked to ``data/raw/extracted/<source key>/``.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import requests

from .config import RAW, RAW_DFE, RAW_UCAS, ensure_dirs
from .sources import SOURCES, Source

EXTRACTED = RAW / "extracted"

# UCAS returns a Drupal error page to clients it does not recognise.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}

CHUNK = 1 << 20


def archive_path(source: Source) -> Path:
    root = RAW_UCAS if source.publisher == "UCAS" else RAW_DFE
    return root / source.filename


def extract_dir(source: Source) -> Path:
    return EXTRACTED / source.key


def download(source: Source, force: bool = False) -> Path:
    """Fetch one archive, skipping it if we already hold a copy."""
    target = archive_path(source)
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and not force:
        print(f"  have  {source.filename} ({target.stat().st_size:,} bytes)")
        return target

    print(f"  get   {source.filename} <- {source.url}")
    partial = target.with_suffix(target.suffix + ".part")
    with requests.get(source.url, headers=HEADERS, stream=True, timeout=1800) as resp:
        resp.raise_for_status()
        with partial.open("wb") as fh:
            for chunk in resp.iter_content(CHUNK):
                fh.write(chunk)
    partial.replace(target)
    print(f"        {target.stat().st_size:,} bytes")
    return target


def unpack(source: Source, force: bool = False) -> list[Path]:
    """Extract the members this source declares.

    Member names are matched on their suffix rather than compared exactly:
    UCAS occasionally ships the same archive with and without a top-level
    directory, and that should not break the run.
    """
    if not source.members:
        return []

    archive = archive_path(source)
    out_dir = extract_dir(source)
    out_dir.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        for member in source.members:
            matches = [n for n in names if n.replace("\\", "/").endswith(member)]
            if not matches:
                raise FileNotFoundError(f"{member!r} not in {archive.name}")
            name = matches[0]
            target = out_dir / Path(name).name
            info = zf.getinfo(name)
            if target.exists() and target.stat().st_size == info.file_size and not force:
                written.append(target)
                continue
            with zf.open(name) as src, target.open("wb") as dst:
                while True:
                    chunk = src.read(CHUNK)
                    if not chunk:
                        break
                    dst.write(chunk)
            print(f"        unpacked {target.name} ({target.stat().st_size:,} bytes)")
            written.append(target)
    return written


def fetch_all(keys: list[str] | None = None, force: bool = False) -> None:
    ensure_dirs()
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        if keys and source.key not in keys:
            continue
        print(f"{source.key} [{source.publisher}]")
        download(source, force=force)
        unpack(source, force=force)
