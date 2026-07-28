"""
EXTRACT phase of the ETL pipeline.

Reads a raw file exported from a bibliographic database and returns a
list of raw records (list[dict]) without applying any interpretation:
all tabular values are read as plain strings (dtype=str) so that type
decisions are taken exclusively by the TRANSFORM phase.

The dispatch is dictionary-driven: EXTRACTORS maps a (source, extension)
pair to the reader callable. Plain-text formats are read with the
rudimentary parsers already present in www/services/parsers.py, as
required by the project specification (Base Level).
"""

import os

import pandas as pd

from .mappings import SOURCE_ALIASES


class UnsupportedSourceError(ValueError):
    """Raised when no extractor is registered for a (source, extension) pair."""


def normalize_source(source):
    """Return the canonical source token (e.g. 'scopus' -> 'SCOPUS').

    Args:
        source: Source name as typed by the user / dashboard select input.

    Raises:
        UnsupportedSourceError: If the source is unknown.
    """
    token = str(source).strip().lower()
    if token in SOURCE_ALIASES:
        return SOURCE_ALIASES[token]
    if token.upper() in SOURCE_ALIASES.values():
        return token.upper()
    raise UnsupportedSourceError(
        f"Unknown source '{source}'. Supported: {sorted(set(SOURCE_ALIASES.values()))}"
    )


def _read_table(path, **kwargs):
    """Read a CSV/XLSX file with every cell as a string ('' for blanks).

    Reading with dtype=str and keep_default_na=False is the core of the
    robustness contract: pandas never guesses types (so values such as
    'Suppl 2' in an Issue column can no longer crash the pipeline) and
    missing cells surface as empty strings instead of NaN.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(path, dtype=str, keep_default_na=False, **kwargs)
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding_errors="replace", **kwargs)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _extract_scopus_csv(path):
    """Scopus CSV export -> list of raw record dicts."""
    return _read_table(path).to_dict(orient="records")


def _extract_dimensions(path):
    """Dimensions XLSX/CSV export -> list of raw record dicts.

    Dimensions exports carry a one-line notice ("About the data: ...")
    above the real header; the reader detects it and skips it instead of
    hardcoding skiprows=1, so both raw and cleaned exports load.
    """
    df = _read_table(path)
    if "Title" not in df.columns and "Authors" not in df.columns:
        df = _read_table(path, skiprows=1)
    return df.to_dict(orient="records")


def _extract_pubmed_txt(path):
    """PubMed/MEDLINE tagged .txt export -> list of raw record dicts.

    Delegates to the rudimentary parser already present in the
    repository (www/services/parsers.py::parse_pubmed_data).
    """
    from www.services.parsers import parse_pubmed_data

    return parse_pubmed_data(path)


def _extract_wos_txt(path):
    """Web of Science .txt/.ciw export -> list of raw record dicts.

    Delegates to www/services/parsers.py::parse_wos_data.
    """
    from www.services.parsers import parse_wos_data

    return parse_wos_data(path)


#: Dispatcher table: (canonical source, file extension) -> reader.
EXTRACTORS = {
    ("SCOPUS", ".csv"): _extract_scopus_csv,
    ("DIMENSIONS", ".xlsx"): _extract_dimensions,
    ("DIMENSIONS", ".csv"): _extract_dimensions,
    ("PUBMED", ".txt"): _extract_pubmed_txt,
    ("WEB_OF_SCIENCE", ".txt"): _extract_wos_txt,
    ("WEB_OF_SCIENCE", ".ciw"): _extract_wos_txt,
}


def is_supported(source, filename):
    """Return True if the ETL pipeline can process this (source, file) pair."""
    try:
        canonical = normalize_source(source)
    except UnsupportedSourceError:
        return False
    ext = os.path.splitext(str(filename))[1].lower()
    return (canonical, ext) in EXTRACTORS


def extract(filepath, source, file_type=None):
    """Dispatch the raw file to the right reader.

    Args:
        filepath: Path of the raw exported file.
        source: Database name (any alias accepted by normalize_source).
        file_type: Optional extension override (e.g. '.csv'). Useful when
            the uploaded temp file lost its original name.

    Returns:
        (records, canonical_source): the raw records as list[dict] and
        the canonical source token (e.g. 'SCOPUS').

    Raises:
        UnsupportedSourceError: If no extractor exists for the pair.
    """
    canonical = normalize_source(source)
    ext = (file_type or os.path.splitext(str(filepath))[1]).lower()
    if not ext.startswith("."):
        ext = "." + ext
    reader = EXTRACTORS.get((canonical, ext))
    if reader is None:
        raise UnsupportedSourceError(
            f"No extractor registered for source={canonical}, extension={ext}"
        )
    records = reader(filepath)
    if not records:
        raise ValueError(f"No records found in {filepath} (source={canonical})")
    return records, canonical
