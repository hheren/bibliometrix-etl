# A source-agnostic ETL pipeline for bibliometrix-python

> **This is a derivative work.** The application itself — the Shiny dashboard and its
> 43 analytical functions — is [bibliometrix-python](https://github.com/PRAISELab-PicusLab/bibliometrix-python)
> by the PRAISELab Team (University of Naples Federico II), redistributed under GPL-2.0+.
> **My contribution is the `www/services/etl/` package** and the three integration
> changes listed in [NOTICE.md](NOTICE.md). The original project README is preserved
> as [README.upstream.md](README.upstream.md).

---

## What this adds

The upstream application could only reliably ingest Web of Science-shaped input. Data
from other bibliographic databases either crashed the importer or reached the analytical
functions with missing columns and `NaN` values.

This repository adds an **Extract → Transform → Derive → Validate** pipeline behind a
single entry point, `convert2df(filepath, source)` — the role played by `convert2df()`
in the R version of bibliometrix. Raw exports are standardized into one validated
schema, so the analytical functions no longer need to know where the data came from.

### Supported inputs

| Database | Formats | Test collection |
|---|---|---|
| Scopus | `.csv` | 200 records |
| Dimensions | `.xlsx`, `.csv` | 500 records |
| PubMed | `.txt` (MEDLINE) | 1329 records |
| Web of Science | `.txt`, `.ciw` | 153 records |

Every standardized frame carries the same 35 columns, 24 of them mandatory. Sources
outside this table — Lens and Cochrane exports, BibTeX files — are detected by
`is_supported()` and transparently fall back to the original ingestion path, so no
previously working upload is broken.

## The problem, measured

| Source | Before | After |
|---|---|---|
| Web of Science TXT | 11/11 functions OK | **13/13 OK** |
| Scopus CSV | **import crashes** — `ValueError: invalid literal for int() with base 10: 'Suppl 2'` → no function runnable | **13/13 OK** |
| Dimensions XLSX | 11/11 OK, but 240 `NaN` cells in the frame | **13/13 OK**, zero `NaN` |
| PubMed TXT | 11/11 OK | **13/13 OK** |

The Scopus failure was reproducible on the repository's *own* sample file. Both
before/after runs are committed as machine-readable evidence in
[`etl_demo/results_legacy.json`](etl_demo/results_legacy.json) and
[`etl_demo/results_etl.json`](etl_demo/results_etl.json).

## Architecture

```
convert2df(filepath, source)                    www/services/etl/standardizer.py
 │
 ├─ EXTRACT    extract.py     raw file ─▶ list[dict], every value a plain string
 ├─ TRANSFORM  transform.py   rename via mapping dicts + enforce type contracts
 ├─ DERIVE     derive.py      SR / SR_FULL / AU_UN calculated fields
 └─ VALIDATE   validate.py    schema + contract enforcement, raises on violation
```

Three ideas carry the design:

**Source differences are data, not code.** `mappings.py` holds one dictionary per
database — 101 column mappings in total — translating proprietary column names to
standard WoS field tags (`"Authors" → AU`, `"Cited by" → TC`). Supporting a new
database means adding a dictionary; the transform phase does not change. Field-level
exceptions live in a `FORMATTERS` lookup table of 31 callables keyed by
`(source, tag)`, so the row loop contains no `if source == ...` chains.

**Extraction is typeless.** Tabular files are read with `dtype=str,
keep_default_na=False`; pandas never guesses. This is what makes values like
`"Suppl 2"` harmless. Type decisions belong to the target schema, not to the source
file, so they are deferred to the transform phase.

**Contracts are enforced, not assumed.** Multi-value fields are `list[str]`; `TC` is
`int` with null → `0`; `PY` is a 4-digit `int` (rows without a parseable year are
dropped *and counted*); everything else is `str` with null → `""`. Before the frame is
released, `validate_dataframe()` re-checks all of it plus the presence of the 24
mandatory columns, and raises under `strict=True`. No `NaN` can reach a function.

Calculated fields reuse what already exists: `SR` is not reimplemented, the pipeline
invokes the repository's own `www/services/metatagextraction.py::SR` on the
standardized frame.

## Quick start

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m shiny run --port 8123 app.py
```

Open <http://localhost:8123> → **Data → Import or Load → Import raw data file(s)**,
pick a database and upload a raw export.

Programmatic use:

```python
from www.services.etl import convert2df, to_standard_csv

df = convert2df("sources/new/SCOPUS/scopus_collection.csv", "scopus")
to_standard_csv(df, "scopus_standard.csv")   # multi-value fields joined with ';'
```

## Reproducing the evidence

```bash
.venv/bin/python etl_demo/standardize_all.py         # all 4 sources + CSV round trip
.venv/bin/python etl_demo/run_function_tests.py legacy   # baseline: Scopus crashes
.venv/bin/python etl_demo/run_function_tests.py etl      # 52/52 green
```

The test suite runs ten analytical functions — `annual_production`,
`average_citations`, `relevant_sources`, `bradford_law`, `relevant_authors`,
`lotka_law`, `wordcloud`, `frequent_words`, `treemap`, `relevant_affiliations` — as 13
invocations (including field variants) against each of the four sources, on
collections of 153–1329 records.

## Roadmap

- [ ] Convert the demo scripts into a `pytest` suite; add CI
- [ ] Additional sources — Lens CSV, Cochrane TXT, Scopus BibTeX, WoS BibTeX
- [ ] Retrieve records directly from the OpenAlex and PubMed E-utilities APIs
      (cursor pagination, rate limiting, retry) reusing the same transform phase
- [ ] Extend coverage from the ten selected functions to all 43
- [ ] Extract the pipeline as an installable package

## License

GNU General Public License v2.0 or later — the same terms as the upstream project.
The license text is in [LICENSE](LICENSE), the upstream copyright notice in
[COPYRIGHT](COPYRIGHT), and the list of changes made here in [NOTICE.md](NOTICE.md).
