#!/usr/bin/env python3
"""
preprocess.py — Convert raw downloaded data files into optimized formats.

Steps:
  1. STRING TSV.gz → filtered Parquet (score ≥ 700) for fast graph loading
  2. Validate DGIdb file is present and parseable

Run:
    python -m helix.scripts.preprocess [--data-dir data/] [--score-threshold 700]
"""
import argparse
import sys
from pathlib import Path

import pandas as pd


def preprocess_string(data_dir: Path, score_threshold: int) -> None:
    """
    Filter STRING TSV by combined_score and save as Parquet.
    """
    # Find the raw STRING file (compressed or uncompressed)
    candidates = list(data_dir.glob("9606.protein.links.detailed.*"))
    if not candidates:
        candidates = list(data_dir.glob("9606.protein.links.full.*"))
    if not candidates:
        print(f"  [skip] No STRING file found in {data_dir}")
        return

    raw_path = candidates[0]
    parquet_path = data_dir / "string_filtered.parquet"

    if parquet_path.exists():
        print(f"  [skip] {parquet_path.name} already exists")
        return

    print(f"  [processing] {raw_path.name} → {parquet_path.name}")
    print(f"  Reading (this may take a minute for ~2GB) ...")

    compression = "gzip" if raw_path.suffix == ".gz" else None
    df = pd.read_csv(raw_path, sep=" ", compression=compression)
    print(f"  Raw edges: {len(df):,}")

    # Filter by combined_score
    df = df[df["combined_score"] >= score_threshold].copy()
    print(f"  After filtering (≥{score_threshold}): {len(df):,}")

    # Save as Parquet for fast future loading
    df.to_parquet(parquet_path, index=False)
    print(f"  [done] Saved to {parquet_path.name} ({parquet_path.stat().st_size / 1e6:.1f} MB)")


def validate_dgidb(data_dir: Path) -> None:
    """Check DGIdb file is present and parseable."""
    path = data_dir / "dgidb_interactions.tsv"
    if not path.exists():
        print(f"  [missing] {path.name} — run download_data.py first")
        return

    df = pd.read_csv(path, sep="\t", nrows=5)
    print(f"  [ok] {path.name} — columns: {list(df.columns)[:6]}")
    total = sum(1 for _ in open(path)) - 1
    print(f"  [ok] {total:,} interaction records")


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess HELIX data files")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--score-threshold", type=int, default=700)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    if not data_dir.exists():
        print(f"Data directory not found: {data_dir.resolve()}")
        print("Run: python -m helix.scripts.download_data first")
        sys.exit(1)

    print(f"Preprocessing data in: {data_dir.resolve()}\n")

    print("Step 1: STRING → filtered Parquet")
    preprocess_string(data_dir, args.score_threshold)

    print("\nStep 2: Validate DGIdb")
    validate_dgidb(data_dir)

    print("\nPreprocessing complete.")
    print("You can now run: uvicorn helix.main:app --reload")


if __name__ == "__main__":
    main()
