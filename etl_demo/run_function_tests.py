"""
Test harness: runs the 10 selected analytical functions against a DataFrame
produced either by the legacy pipeline (biblio_json) or by the new ETL
pipeline (convert2df), and reports which functions crash and why.

Usage:
    python etl_demo/run_function_tests.py legacy   # baseline (before ETL)
    python etl_demo/run_function_tests.py etl      # after ETL
"""
import os
import sys
import json
import traceback
import warnings

os.environ.setdefault("MPLBACKEND", "Agg")
warnings.filterwarnings("ignore")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
os.chdir(REPO_ROOT)  # metatagextraction opens www/static/... with relative paths

import pandas as pd
from io import StringIO


class RV:
    """Minimal stand-in for shiny's reactive.Value used by the functions."""

    def __init__(self, value):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


DATASETS = {
    "wos": ("sources/new/WOS/WoS_collection.txt", "wos"),
    "scopus": ("sources/new/SCOPUS/scopus_collection.csv", "scopus"),
    "dimensions": ("sources/Dimensions/Dimensions.xlsx", "dimensions"),
    "pubmed": ("sources/new/PUBMED/pubmed-coronaryhe-set.txt", "pubmed"),
}


def build_legacy_df(path, source):
    """Run the current (legacy) ingestion pipeline of the repository."""
    from www.services.format_functions import biblio_json

    file_type = os.path.splitext(path)[1]
    js = biblio_json(path, source, file_type, "both")
    return pd.read_json(StringIO(js))


def build_etl_df(path, source):
    """Run the new ETL pipeline."""
    from www.services.etl import convert2df

    return convert2df(path, source)


def run_functions(df, label):
    from functions.get_annualproduction import get_annual_production
    from functions.get_averagecitations import get_average_citations
    from functions.get_relevantsources import get_relevant_sources
    from functions.get_bradfordlaw import get_bradford_law
    from functions.get_relevantauthors import get_relevant_authors
    from functions.get_lotkalaw import get_lotka_law
    from functions.get_wordcloud import get_wordcloud
    from functions.get_frequentwords import get_frequent_words
    from functions.get_treemap import get_treemap
    from functions.get_relevantaffiliations import get_relevant_affiliations

    tests = [
        ("get_annual_production", lambda: get_annual_production(RV(df.copy()))),
        ("get_average_citations", lambda: get_average_citations(RV(df.copy()))),
        ("get_relevant_sources", lambda: get_relevant_sources(RV(df.copy()), 10)),
        ("get_bradford_law", lambda: get_bradford_law(RV(df.copy()))),
        ("get_relevant_authors", lambda: get_relevant_authors(RV(df.copy()), 10)),
        ("get_lotka_law", lambda: get_lotka_law(RV(df.copy()))),
        ("get_wordcloud[DE]", lambda: get_wordcloud(RV(df.copy()), 1, 50, "DE", None, None)),
        ("get_wordcloud[TI]", lambda: get_wordcloud(RV(df.copy()), 1, 50, "TI", None, None)),
        ("get_frequent_words[DE]", lambda: get_frequent_words(RV(df.copy()), 1, 10, "DE", None, None)),
        ("get_treemap[ID]", lambda: get_treemap(RV(df.copy()), 1, 10, "ID", None, None)),
        ("get_treemap[DE]", lambda: get_treemap(RV(df.copy()), 1, 10, "DE", None, None)),
        ("get_relevant_affiliations[C1]", lambda: get_relevant_affiliations(RV(df.copy()), 10, "no")),
        ("get_relevant_affiliations[AU_UN]", lambda: get_relevant_affiliations(RV(df.copy()), 10, "yes")),
    ]

    results = {}
    for name, fn in tests:
        try:
            fn()
            results[name] = "OK"
        except Exception as e:
            tb = traceback.format_exc().strip().splitlines()
            results[name] = f"FAIL: {type(e).__name__}: {e} | at: {tb[-3].strip() if len(tb) >= 3 else ''}"
    print(f"\n===== {label} =====")
    for name, res in results.items():
        status = "✅" if res == "OK" else "❌"
        print(f"  {status} {name}: {res if res != 'OK' else 'OK'}")
    return results


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "legacy"
    only = sys.argv[2:] or list(DATASETS)
    builder = build_legacy_df if mode == "legacy" else build_etl_df

    all_results = {}
    for key in only:
        path, source = DATASETS[key]
        label = f"{mode.upper()} | {source} | {os.path.basename(path)}"
        try:
            df = builder(path, source)
            print(f"\n[{key}] conversion OK -> {df.shape[0]} rows, {df.shape[1]} cols")
        except Exception as e:
            print(f"\n[{key}] CONVERSION FAILED: {type(e).__name__}: {e}")
            traceback.print_exc()
            all_results[key] = {"__conversion__": f"FAIL: {e}"}
            continue
        all_results[key] = run_functions(df, label)

    out = os.path.join(REPO_ROOT, "etl_demo", f"results_{mode}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()
