# Source-agnostic ETL pipeline (`convert2df`) for Bibliometrix-Python

**Course project — Data Science 2025/2026 (Prof. V. Moscato) — Base Level**
**Author: Hasan <SOYADINI-EKLE> (working alone)**

This PR adds a robust, source-agnostic **Extract → Transform → Load pipeline** that
replicates the role of `convert2df()` in the R version of Bibliometrix. Raw exports
from **Scopus (CSV), Dimensions (XLSX/CSV), PubMed (TXT/MEDLINE) and Web of Science
(TXT/CIW)** are standardized into a single validated schema so the analytical
functions and the Shiny dashboard no longer depend on Web of Science-shaped input.

---

## 1. Problems found in the current implementation

| # | Problem | Evidence |
|---|---------|----------|
| 1 | **No single entry point**: ingestion goes `biblio_json` → `process_single_file` → 30+ `format_XX_column` functions | `www/services/format_functions.py` |
| 2 | **Scattered, hardcoded logic**: every `format_XX_column` re-implements `if source == ... / if file_type == ...` branches | e.g. `format_au_column` (100+ lines of per-source branches) |
| 3 | **Weak type enforcement / crashes on real data**: `format_is_column` does `int(entry.get('Issue',''))`, so the repository's own Scopus sample crashes with `ValueError: invalid literal for int() with base 10: 'Suppl 2'` — *no Scopus CSV could be loaded at all* | reproduced in `etl_demo/results_legacy.json` |
| 4 | **Inconsistent null handling**: legacy output for Dimensions still contains 240 NaN cells; downstream functions apply `.dropna()` / `isinstance(x, list)` defensively and silently lose rows | measured on `sources/Dimensions/Dimensions.xlsx` |
| 5 | **Two incompatible internal formats coexist**: the upload flow produces Python lists, while `sources/samples/sample.xlsx` (R export, `DB="ISI"`) stores `;`-joined uppercase strings; functions disagree on which one they expect (`ast.literal_eval` in `tabletag.py` vs `explode()` elsewhere) | `www/services/tabletag.py:31` |
| 6 | **Fragile functions on missing fields**: `get_wordcloud` crashes with `IndexError` when the selected field is empty in the dataset (e.g. Dimensions has no author keywords) | patched, see §4 |

## 2. Architecture

New package **`www/services/etl/`** — four sequential phases behind one entry point,
no monolithic function:

```
convert2df(filepath, source)          # www/services/etl/standardizer.py
 ├─ EXTRACT    extract.py    dispatcher: (source, extension) -> reader
 ├─ TRANSFORM  transform.py  rename via mapping dicts + type contracts
 ├─ DERIVE     derive.py     SR (reuses metatagextraction.SR), AU_UN
 └─ VALIDATE   validate.py   schema + type-contract enforcement
```

### The Dispatcher (Extract)
`EXTRACTORS` is a lookup table `{(source, extension): reader}`. Tabular files are
read with `dtype=str, keep_default_na=False` — **pandas never guesses types**, so
values like `"Suppl 2"` can no longer crash the pipeline. Plain-text formats use the
repository's own rudimentary parsers (`www/services/parsers.py`), as required.

### The Mapping dictionaries (Transform — RENAME)
`mappings.py` is pure data: one dictionary per source maps proprietary column names
to the standard WoS tags (`"Authors" → AU`, `"Cited by" → TC`, `"TA" → JI`, …).
Adding a new database = adding a dictionary, not code. Field-level exceptions
(author parsing, year extraction, page splitting, DOI extraction) live in a
`FORMATTERS` lookup `{(source, tag): callable}` — there is no `if source == ...`
chain in the row-processing loop.

### The Type Contracts (Transform + Validate)
* Multi-value fields (`AU, AF, C1, CR, DE, ID, AU_UN`) → **`list[str]`**, `;` in flat CSV
* `TC` → `int`, null → `0`;  `PY` → `int` 4-digit (rows without a parseable year are dropped **and counted**)
* every other field → `str`, null → `""` — **no NaN/None can reach the output**
* authors normalized to WoS convention `SURNAME INITIALS` (e.g. `Lim, Weng Marc` → `LIM WM`)
* `validate_dataframe()` re-checks all of the above plus the presence of the 24
  mandatory glossary columns before the frame is released; `strict=True` raises.

### Calculated fields
`SR`/`SR_FULL` are **not** re-implemented: the pipeline invokes the existing
`www/services/metatagextraction.py::SR` on the standardized frame, as required by
the specification. `AU_UN`/`AU1_UN` are derived from `C1` for affiliation analyses.

### Dashboard integration
`functions/get_data.py` now routes every supported `(source, file)` pair through
`convert2df` (single or multiple files; on merge the SR key is recomputed).
Unsupported sources (Lens, Cochrane) transparently fall back to the legacy flow.

## 3. Validation test (the 10 selected analytical functions)

Functions chosen (agreed with the instructor — self-selected):
`get_annual_production`, `get_average_citations`, `get_relevant_sources`,
`get_bradford_law`, `get_relevant_authors`, `get_lotka_law`, `get_wordcloud`,
`get_frequent_words`, `get_treemap`, `get_relevant_affiliations`.

`etl_demo/run_function_tests.py` runs them (13 invocations incl. field variants)
against all four sources:

| Source | Legacy pipeline | ETL pipeline |
|---|---|---|
| WoS TXT | 11/11 OK | **13/13 OK** |
| Scopus CSV | **conversion crash** (`int("Suppl 2")`) → 0 functions runnable | **13/13 OK** |
| Dimensions XLSX | 11/11 OK (240 NaN in frame) | **13/13 OK** (0 NaN) |
| PubMed TXT | 11/11 OK | **13/13 OK** |

Dashboard proof: uploading the raw Scopus CSV through *Data → Import or Load*
now shows *“Scopus's file(s) standardized successfully by the ETL pipeline!”*, the
completeness report shows **0 missing / “Excellent” on every mandatory field**, and
the analyses (e.g. Most Relevant Authors) render correctly. Same for Dimensions and
PubMed exports.

## 4. Patches applied to existing functions

* **`functions/get_wordcloud.py`** — crashed with `IndexError: list index out of
  range` (`sorted_words[0][0]`) whenever the selected field was empty in the
  dataset (e.g. author keywords on Dimensions, which does not export them). It now
  renders an explanatory placeholder node instead; the dead `center_word` variable
  was removed. No other function required patching once the data respected the
  contracts — which is the point of the pipeline.

## 5. How to reproduce

```bash
python etl_demo/standardize_all.py       # ETL on all 4 sources + CSV round trip (log: etl_demo/execution_log.txt)
python etl_demo/run_function_tests.py legacy   # baseline failures of the current pipeline
python etl_demo/run_function_tests.py etl      # all functions green on ETL output
shiny run app.py                          # upload any raw export via Data -> Import or Load
```

Standardized example outputs are in `etl_demo/output/*_standard.csv`
(`;`-delimited multi-value fields; `read_standard_csv()` restores the contracts).
