"""
Central mapping dictionaries for the ETL pipeline (the "Lookup Strategy").

This module is pure data: it contains no transformation logic. Every
source-specific column name is mapped here to the standard 2/3-letter
Web of Science (WoS) field tag used internally by Bibliometrix. Adding
support for a new database means adding a new dictionary here - no code
in the transform phase needs to change.

A map value can be either a single tag ("AU") or a tuple of tags
(("PMID", "UT")) when one raw column feeds several standard columns.
"""

# ---------------------------------------------------------------------------
# Standard schema (the Target Schema of the project specification)
# ---------------------------------------------------------------------------

#: Full set of standard columns produced by the pipeline. Superset of the
#: mandatory glossary: it also contains the auxiliary tags already used
#: elsewhere in the codebase (www/services/utils.py -> `columns`).
STANDARD_COLUMNS = [
    "AB", "AF", "AU", "AU1_UN", "AU_UN", "BP", "C1", "CR", "DB", "DE",
    "DI", "DT", "EM", "EP", "FU", "FX", "ID", "IS", "JI", "LA", "OA",
    "OI", "PMID", "PU", "PY", "RP", "SC", "SN", "SO", "SR", "TC", "TI",
    "UT", "VL",
]

#: Columns that MUST exist and satisfy the type contract before the
#: DataFrame is released to the analytical functions (project glossary 4.2).
MANDATORY_COLUMNS = [
    "DB", "UT", "DI", "PMID", "TI", "SO", "JI", "PY", "DT", "LA", "TC",
    "AU", "AF", "C1", "RP", "CR", "DE", "ID", "AB", "VL", "IS", "BP",
    "EP", "SR",
]

# ---------------------------------------------------------------------------
# Type contracts
# ---------------------------------------------------------------------------

#: Multi-value fields: always list[str] in memory, ";"-joined in flat CSV.
LIST_FIELDS = {"AU", "AF", "C1", "CR", "DE", "ID", "AU_UN"}

#: Numeric fields: cast to int, missing values replaced with 0.
INT_FIELDS = {"TC"}

#: Publication year: cast to int (4-digit); records without a parseable
#: year are dropped (and counted) because every longitudinal analysis
#: (annual production, trend topics, filters) requires a numeric year.
YEAR_FIELD = "PY"

#: Standard delimiter used when a multi-value field is serialized back
#: into a flat CSV file.
CSV_LIST_DELIMITER = ";"

# ---------------------------------------------------------------------------
# Source name normalization
# ---------------------------------------------------------------------------

#: Aliases accepted by convert2df / the dashboard select input.
SOURCE_ALIASES = {
    "wos": "WEB_OF_SCIENCE",
    "isi": "WEB_OF_SCIENCE",
    "web_of_science": "WEB_OF_SCIENCE",
    "scopus": "SCOPUS",
    "dimensions": "DIMENSIONS",
    "pubmed": "PUBMED",
}

# ---------------------------------------------------------------------------
# Column maps (raw source column -> standard WoS tag)
# ---------------------------------------------------------------------------

#: Scopus CSV export ("Export" -> CSV, all fields).
SCOPUS_CSV_MAP = {
    "Authors": "AU",
    "Author full names": "AF",
    "Title": "TI",
    "Year": "PY",
    "Source title": "SO",
    "Volume": "VL",
    "Issue": "IS",
    "Page start": "BP",
    "Page end": "EP",
    "Cited by": "TC",
    "DOI": "DI",
    "Affiliations": "C1",
    "Abstract": "AB",
    "Author Keywords": "DE",
    "Index Keywords": "ID",
    "References": "CR",
    "Correspondence Address": "RP",
    "ISSN": "SN",
    "PubMed ID": "PMID",
    "Language of Original Document": "LA",
    "Abbreviated Source Title": "JI",
    "Document Type": "DT",
    "Publisher": "PU",
    "Open Access": "OA",
    "Funding Details": "FU",
    "Funding Texts": "FX",
    "EID": "UT",
}

#: Dimensions XLSX/CSV export (the export contains a notice line above the
#: real header; the extract phase skips it automatically).
DIMENSIONS_MAP = {
    "Publication ID": "UT",
    "DOI": "DI",
    "PMID": "PMID",
    "Title": "TI",
    "Abstract": "AB",
    "Source title": "SO",
    "Anthology title": "SO_ANTHOLOGY",  # kept only as fallback for SO
    "MeSH terms": "ID",
    "PubYear": "PY",
    "Volume": "VL",
    "Issue": "IS",
    "Pagination": ("BP", "EP"),
    "Open Access": "OA",
    "Publication Type": "DT",
    "Authors": ("AU", "AF"),
    "Authors (Raw Affiliation)": "C1",
    "Corresponding Authors": "RP",
    "Times cited": "TC",
    "Funding": "FU",
    "Fields of Research (ANZSRC 2020)": "SC",
    "Cited references": "CR",
}

#: PubMed / MEDLINE tagged export (keys as returned by
#: www/services/parsers.py::parse_pubmed_data - repeated tags are
#: ";"-joined by that parser).
PUBMED_MAP = {
    "PMID": ("PMID", "UT"),
    "TI": "TI",
    "BTI": "TI_BOOK",       # book title fallback
    "AB": "AB",
    "AU": "AU",
    "FAU": "AF",
    "AD": "C1",
    "JT": "SO",
    "TA": "JI",
    "DP": "PY",
    "PT": "DT",
    "LA": "LA",
    "MH": "ID",
    "OT": "DE",
    "VI": "VL",
    "IP": "IS",
    "PG": ("BP", "EP"),
    "LID": "DI",
    "AID": "DI_FALLBACK",
    "GR": "FU",
    "IS": "SN",
}

#: Web of Science plain-text export (keys as returned by
#: www/services/parsers.py::parse_wos_data - every tag maps to a list of
#: physical lines). Identity-like map kept explicit for auditability.
WOS_TXT_MAP = {
    "AU": "AU",
    "AF": "AF",
    "TI": "TI",
    "SO": "SO",
    "JI": "JI",
    "J9": "JI_SHORT",       # fallback for JI
    "LA": "LA",
    "DT": "DT",
    "DE": "DE",
    "ID": "ID",
    "AB": "AB",
    "C1": "C1",
    "RP": "RP",
    "EM": "EM",
    "OI": "OI",
    "FU": "FU",
    "FX": "FX",
    "CR": "CR",
    "TC": "TC",
    "Z9": "TC_ALL",         # fallback for TC
    "PY": "PY",
    "VL": "VL",
    "IS": "IS",
    "BP": "BP",
    "EP": "EP",
    "DI": "DI",
    "SN": "SN",
    "PU": "PU",
    "SC": "SC",
    "OA": "OA",
    "PM": "PMID",
    "UT": "UT",
}

#: Master lookup used by the transform phase.
FIELD_MAPS = {
    "SCOPUS": SCOPUS_CSV_MAP,
    "DIMENSIONS": DIMENSIONS_MAP,
    "PUBMED": PUBMED_MAP,
    "WEB_OF_SCIENCE": WOS_TXT_MAP,
}

# ---------------------------------------------------------------------------
# Multi-value split rules
# ---------------------------------------------------------------------------

#: Default delimiter used to split a raw string into a list, per source.
#: Individual fields can override this via SPLIT_OVERRIDES.
DEFAULT_SPLIT = {
    "SCOPUS": "; ",
    "DIMENSIONS": "; ",
    "PUBMED": ";",
    "WEB_OF_SCIENCE": ";",
}

#: (source, tag) -> delimiter overrides.
SPLIT_OVERRIDES = {
    ("PUBMED", "C1"): ";",
    ("SCOPUS", "CR"): "; ",
}
