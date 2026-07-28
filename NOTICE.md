# NOTICE — Origin, attribution and list of changes

This repository is a **derivative work**. It is not an original project.

## Upstream project

| | |
|---|---|
| Project | [bibliometrix-python](https://github.com/PRAISELab-PicusLab/bibliometrix-python) |
| Copyright | © 2025 PRAISELab Team — University of Naples Federico II |
| Based on | [bibliometrix](https://www.bibliometrix.org/) (R) © 2016 Massimo Aria and Corrado Cuccurullo |
| License | GNU General Public License v2.0 **or later** |
| Baseline commit | `2e2e91c` — "Bibliometrix-Python v1.0.0" (2026-03-08) |

Everything under `app.py`, `functions/`, `lib/`, `sources/` and `www/` — except the
files listed below — is the work of the upstream authors and is redistributed here
unmodified, under the terms of the GPL.

## Changes made in this repository

As required by section 2(a) of the GPL-2.0, the modifications carried by this fork of
the codebase are listed here.

### Added

| Path | Lines | Description |
|---|---:|---|
| `www/services/etl/mappings.py` | 220 | Source→WoS-tag mapping dictionaries (101 column mappings across 4 databases) |
| `www/services/etl/extract.py` | 150 | Typeless extract phase; `(source, extension)` reader dispatcher |
| `www/services/etl/transform.py` | 304 | Rename + type-contract enforcement; 31 field-level formatters |
| `www/services/etl/derive.py` | 49 | Calculated fields (`SR`, `SR_FULL`, `AU_UN`, `AU1_UN`) |
| `www/services/etl/validate.py` | 122 | Schema and type-contract validation |
| `www/services/etl/standardizer.py` | 101 | `convert2df()` entry point and flat-CSV round trip |
| `www/services/etl/__init__.py` | 25 | Public API of the package |
| `etl_demo/` | — | Reproducible execution evidence (scripts, logs, before/after results) |

### Modified

| Path | Change |
|---|---|
| `functions/get_data.py` | Routes supported `(source, file)` pairs through the ETL pipeline; unsupported sources fall back to the original ingestion path unchanged |
| `functions/get_wordcloud.py` | Fixed `IndexError` when the selected field is empty in the dataset; removed an implicit dependency on an undocumented pyvis side effect |
| `www/services/__init__.py` | One import line exposing the ETL package |

No other upstream file has been altered. No dependency was added to
`requirements.txt` — the pipeline uses only pandas and parsers already present in
the repository.

## License of this work

This repository as a whole remains licensed under the **GNU General Public License
v2.0 or later**, the same terms as the upstream project. The added files carry the
same license.

* [LICENSE](LICENSE) — the full text of the GNU General Public License v2.0.
  Section 1 of that license requires it to be distributed with the program; the
  upstream repository did not include it, so it is added here.
* [COPYRIGHT](COPYRIGHT) — the upstream copyright notice and grant, preserved
  verbatim from the file that upstream shipped as `LICENSE`.
