#!/usr/bin/env python3
"""
download_data.py — Download all required external datasets for HELIX.

Datasets:
  1. STRING v12.0 — protein.links.detailed (Homo sapiens, ~2GB compressed)
  2. DGIdb v5    — interactions.tsv (~15MB)
  3. STRING aliases — for gene symbol ↔ STRING ID mapping (~80MB compressed)

Run:
    python -m helix.scripts.download_data [--data-dir data/]
"""
import argparse
import os
import sys
import urllib.request
from pathlib import Path


DATA_URLS = {
    "string_links": (
        "https://stringdb-downloads.org/download/"
        "protein.links.detailed.v12.0/9606.protein.links.detailed.v12.0.txt.gz",
        "9606.protein.links.detailed.v12.0.txt.gz",
    ),
    "dgidb_interactions": (
        "https://dgidb.org/data/monthly_tsvs/2024-Jan/interactions.tsv",
        "dgidb_interactions.tsv",
    ),
    "string_aliases": (
        "https://stringdb-downloads.org/download/"
        "protein.aliases.v12.0/9606.protein.aliases.v12.0.txt.gz",
        "9606.protein.aliases.v12.0.txt.gz",
    ),
}


def download_file(url: str, dest: Path) -> None:
    if dest.exists():
        print(f"  [skip] {dest.name} already exists")
        return
    print(f"  [downloading] {dest.name} ...")
    tmp = dest.with_suffix(".tmp")
    try:
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(dest)
        print(f"  [done] {dest.name}")
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        print(f"  [error] Failed to download {url}: {exc}", file=sys.stderr)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Download HELIX data files")
    parser.add_argument("--data-dir", default="data", help="Directory to save data files")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    print(f"Downloading datasets to: {data_dir.resolve()}\n")

    for key, (url, filename) in DATA_URLS.items():
        dest = data_dir / filename
        try:
            download_file(url, dest)
        except Exception:
            print(f"  Skipping {key} due to error — you can retry manually.", file=sys.stderr)

    print()
    print("All downloads complete.")
    print("Next step: run  python -m helix.scripts.preprocess  to filter and convert to Parquet.")


if __name__ == "__main__":
    main()
