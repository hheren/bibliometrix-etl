"""
Execution-evidence script: runs the full ETL pipeline on one raw export
per supported source, prints a phase-by-phase log, writes the
standardized CSV files and verifies the CSV round trip.

Usage:
    python etl_demo/standardize_all.py
"""
import os
import sys
import logging
import warnings

os.environ.setdefault("MPLBACKEND", "Agg")
warnings.filterwarnings("ignore")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
os.chdir(REPO_ROOT)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

from www.services.etl import (  # noqa: E402
    convert2df,
    to_standard_csv,
    read_standard_csv,
    validate_dataframe,
    MANDATORY_COLUMNS,
)

DATASETS = [
    ("sources/new/SCOPUS/scopus_collection.csv", "scopus"),
    ("sources/Dimensions/Dimensions.xlsx", "dimensions"),
    ("sources/new/PUBMED/pubmed-coronaryhe-set.txt", "pubmed"),
    ("sources/new/WOS/WoS_collection.txt", "wos"),
]

OUT_DIR = os.path.join(REPO_ROOT, "etl_demo", "output")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    print("=" * 72)
    print("ETL pipeline execution evidence — Base Level")
    print("=" * 72)
    for path, source in DATASETS:
        print(f"\n### SOURCE: {source} | file: {path}")
        df = convert2df(path, source)

        report = validate_dataframe(df, strict=False)
        print(f"  rows={len(df)}  cols={df.shape[1]}  validation={'OK' if report.ok else report.errors}")
        print(f"  stats: {report.stats}")
        missing = [c for c in MANDATORY_COLUMNS if c not in df.columns]
        print(f"  mandatory columns missing: {missing or 'none'}")
        print(f"  sample AU: {df['AU'].iloc[0]}")
        print(f"  sample SR: {df['SR'].iloc[0]}")

        out_csv = os.path.join(OUT_DIR, f"{source}_standard.csv")
        to_standard_csv(df, out_csv)

        # Round trip: reload the flat CSV and re-validate the contracts.
        df2 = read_standard_csv(out_csv)
        rt = validate_dataframe(df2, strict=False)
        print(f"  CSV round-trip: {out_csv} -> reload validation {'OK' if rt.ok else rt.errors}")
    print("\nAll sources standardized. Files in etl_demo/output/")


if __name__ == "__main__":
    main()
