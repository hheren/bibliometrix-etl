# etl_demo — execution evidence for the ETL pipeline

Contents:

| File | Purpose |
|---|---|
| `standardize_all.py` | Runs `convert2df` on one raw export per source (Scopus CSV, Dimensions XLSX, PubMed TXT, WoS TXT), validates, writes the standardized CSVs and checks the CSV round trip. |
| `run_function_tests.py` | Runs the 10 selected analytical functions against either the legacy pipeline (`legacy`) or the new ETL pipeline (`etl`) and records pass/fail per source. |
| `execution_log.txt` | Captured output of `standardize_all.py`. |
| `results_legacy.json` / `results_etl.json` | Machine-readable before/after test results. |
| `output/*_standard.csv` | Standardized flat CSVs (multi-value fields joined with `;`). |
| `PR_DESCRIPTION.md` | The project report used as the Pull Request body. |

Run everything from the repository root:

```bash
python etl_demo/standardize_all.py
python etl_demo/run_function_tests.py legacy
python etl_demo/run_function_tests.py etl
```
