"""
TRANSFORM phase of the ETL pipeline.

Turns the raw records returned by the EXTRACT phase into a standardized
pandas DataFrame that follows the WoS-tag Target Schema and its type
contracts:

* multi-value fields (AU, AF, C1, CR, DE, ID, ...)  -> list[str]
* citation counts (TC)                              -> int (null -> 0)
* publication year (PY)                             -> int (rows without
  a parseable 4-digit year are dropped and counted, because every
  longitudinal analysis requires a numeric year)
* every other field                                 -> str (null -> "")

No NaN/None survives this phase. The logic is driven entirely by the
dictionaries in mappings.py plus the FORMATTERS lookup below - there are
no `if source == ...` chains in the row-processing loop.
"""

import re

import pandas as pd

from .mappings import (
    DEFAULT_SPLIT,
    FIELD_MAPS,
    INT_FIELDS,
    LIST_FIELDS,
    SPLIT_OVERRIDES,
    STANDARD_COLUMNS,
)

_WS = re.compile(r"\s+")
_YEAR = re.compile(r"\b(1[89]\d{2}|20\d{2})\b")
_PARENS_ID = re.compile(r"\s*\([^)]*\)\s*$")


def _clean_str(value):
    """Collapse whitespace and strip; None/NaN-like values become ''."""
    if value is None:
        return ""
    text = str(value)
    if text.lower() in ("nan", "none", "null", "na"):
        return ""
    return _WS.sub(" ", text).strip()


def _as_text(value):
    """Join list-of-lines values (WoS parser output) into a single string."""
    if isinstance(value, list):
        return _clean_str(" ".join(str(v) for v in value))
    return _clean_str(value)


def _split_list(value, sep):
    """Split a raw value into a clean list[str] (drops empty items)."""
    if isinstance(value, list):
        items = [_clean_str(v) for v in value]
    else:
        items = [_clean_str(v) for v in _clean_str(value).split(sep)]
    return [i for i in items if i]


def _initials(given):
    """'John Robert' -> 'JR'; an already-abbreviated 'JR' stays 'JR'."""
    tokens = [t for t in re.split(r"[\s\-.]+", given.strip()) if t]
    if len(tokens) == 1 and tokens[0].isupper() and len(tokens[0]) <= 3:
        return tokens[0]
    return "".join(t[0].upper() for t in tokens if t)


def _merge_trailing_initials(name):
    """'LIM W M' -> 'LIM WM' (trailing single-letter tokens are initials)."""
    tokens = name.split(" ")
    tail = []
    while len(tokens) > 1 and len(tokens[-1]) == 1:
        tail.insert(0, tokens.pop())
    if tail:
        return " ".join(tokens) + " " + "".join(tail)
    return name


def _norm_author(name):
    """Normalize any author spelling to the WoS 'SURNAME INITIALS' form.

    Handles 'Surname, Given Names', 'Surname, GN', 'Surname G.N.' and
    trailing numeric ids like 'Surname, Given (57190...)'.
    """
    name = _PARENS_ID.sub("", _clean_str(name))
    name = name.replace(".", " ")
    name = _WS.sub(" ", name).strip()
    if not name:
        return ""
    if "," in name:
        surname, given = name.split(",", 1)
        ini = _initials(given)
        return f"{surname.strip()} {ini}".strip().upper()
    return _merge_trailing_initials(name.upper())


def _norm_fullname(name):
    """Normalize a full author name ('Surname, Given (id)') for AF."""
    return _PARENS_ID.sub("", _clean_str(name)).upper()


def _author_list(value, sep):
    """Split + normalize an author field into list[str] of 'SURNAME IN'."""
    return [a for a in (_norm_author(x) for x in _split_list(value, sep)) if a]


def _fullname_list(value, sep):
    """Split + normalize a full-name field into list[str]."""
    return [a for a in (_norm_fullname(x) for x in _split_list(value, sep)) if a]


def _keyword_list(value, sep):
    """Split a keyword field and uppercase each keyword."""
    return [k.upper() for k in _split_list(value, sep)]


def _year(value):
    """Extract a 4-digit publication year as int, or None."""
    match = _YEAR.search(_as_text(value))
    return int(match.group(1)) if match else None


def _int_or_zero(value):
    """Cast to int; anything unparseable (or empty) becomes 0."""
    text = _as_text(value)
    try:
        return int(float(text))
    except (TypeError, ValueError):
        return 0


def _page_part(value, index):
    """'371-379' -> BP '371' (index 0) / EP '379' (index 1)."""
    parts = _as_text(value).split("-")
    return _clean_str(parts[index]) if index < len(parts) else ""


def _pubmed_doi(value):
    """Pick the '[doi]' entry from PubMed LID/AID fields."""
    for item in _split_list(value, ";"):
        if item.lower().endswith("[doi]"):
            return item[:-5].strip()
    return ""


def _upper_text(value):
    """Scalar text normalized to uppercase (SO / JI convention)."""
    return _as_text(value).upper()


# ---------------------------------------------------------------------------
# Field-level formatters: (source, tag) -> callable(raw_value) -> clean value.
# A formatter overrides the generic per-category handling; everything not
# listed here falls back to the type contract defaults.
# ---------------------------------------------------------------------------
FORMATTERS = {
    # --- authors ---------------------------------------------------------
    ("SCOPUS", "AU"): lambda v: _author_list(v, "; "),
    ("SCOPUS", "AF"): lambda v: _fullname_list(v, "; "),
    ("DIMENSIONS", "AU"): lambda v: _author_list(v, "; "),
    ("DIMENSIONS", "AF"): lambda v: _fullname_list(v, "; "),
    ("PUBMED", "AU"): lambda v: _author_list(v, ";"),
    ("PUBMED", "AF"): lambda v: _fullname_list(v, ";"),
    ("WEB_OF_SCIENCE", "AU"): lambda v: [_norm_author(x) for x in (v if isinstance(v, list) else [v])],
    ("WEB_OF_SCIENCE", "AF"): lambda v: [_norm_fullname(x) for x in (v if isinstance(v, list) else [v])],
    # --- keywords ----------------------------------------------------------
    ("SCOPUS", "DE"): lambda v: _keyword_list(v, "; "),
    ("SCOPUS", "ID"): lambda v: _keyword_list(v, "; "),
    ("DIMENSIONS", "ID"): lambda v: _keyword_list(v, "; "),
    ("PUBMED", "DE"): lambda v: _keyword_list(v, ";"),
    ("PUBMED", "ID"): lambda v: _keyword_list(v, ";"),
    ("WEB_OF_SCIENCE", "DE"): lambda v: _keyword_list(_as_text(v), ";"),
    ("WEB_OF_SCIENCE", "ID"): lambda v: _keyword_list(_as_text(v), ";"),
    # --- year / citations / pages / ids ------------------------------------
    ("PUBMED", "PY"): _year,
    ("PUBMED", "BP"): lambda v: _page_part(v, 0),
    ("PUBMED", "EP"): lambda v: _page_part(v, 1),
    ("PUBMED", "DI"): _pubmed_doi,
    ("PUBMED", "DI_FALLBACK"): _pubmed_doi,
    ("PUBMED", "DT"): lambda v: "; ".join(_split_list(v, ";")),
    ("DIMENSIONS", "BP"): lambda v: _page_part(v, 0),
    ("DIMENSIONS", "EP"): lambda v: _page_part(v, 1),
    # --- journal names (uppercase convention, consistent with R output) ----
    ("SCOPUS", "SO"): _upper_text,
    ("SCOPUS", "JI"): _upper_text,
    ("DIMENSIONS", "SO"): _upper_text,
    ("PUBMED", "SO"): _upper_text,
    ("PUBMED", "JI"): _upper_text,
    ("WEB_OF_SCIENCE", "SO"): _upper_text,
    ("WEB_OF_SCIENCE", "JI"): _upper_text,
    ("WEB_OF_SCIENCE", "JI_SHORT"): _upper_text,
}

#: Pseudo-tags that only fill their target when the target is empty.
FALLBACK_TAGS = {
    "TI_BOOK": "TI",
    "SO_ANTHOLOGY": "SO",
    "JI_SHORT": "JI",
    "TC_ALL": "TC",
    "DI_FALLBACK": "DI",
}


def _split_sep(source, tag):
    """Delimiter used to split a raw multi-value string for (source, tag)."""
    return SPLIT_OVERRIDES.get((source, tag), DEFAULT_SPLIT[source])


def _format_value(source, tag, value):
    """Apply the registered formatter or the generic category default."""
    formatter = FORMATTERS.get((source, tag))
    if formatter is not None:
        return formatter(value)
    if tag in LIST_FIELDS:
        return _split_list(value, _split_sep(source, tag))
    return _as_text(value)


def _map_record(record, source):
    """RENAME step: raw source columns -> standard tags (lookup strategy)."""
    fmap = FIELD_MAPS[source]
    row = {}
    for raw_key, targets in fmap.items():
        if raw_key not in record:
            continue
        value = record[raw_key]
        if value is None:
            continue
        for tag in (targets if isinstance(targets, tuple) else (targets,)):
            row[tag] = value
    return row


def _resolve_fallbacks(row, source):
    """Fold pseudo-tags (JI_SHORT, TC_ALL, ...) into their real target."""
    for pseudo, target in FALLBACK_TAGS.items():
        raw = row.pop(pseudo, None)
        if raw is None:
            continue
        current = _as_text(row.get(target, ""))
        if not current:
            row[target] = raw
    return row


def transform(records, source):
    """Transform raw records into the standardized DataFrame.

    Args:
        records: list[dict] produced by the EXTRACT phase.
        source: Canonical source token (e.g. 'SCOPUS').

    Returns:
        (df, report): the standardized DataFrame and a dict with counters
        (rows_in, rows_out, dropped_no_year).
    """
    rows = []
    for record in records:
        mapped = _resolve_fallbacks(_map_record(record, source), source)
        rows.append({tag: _format_value(source, tag, value) for tag, value in mapped.items()})

    df = pd.DataFrame(rows)

    # Guarantee the presence of every standard column.
    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = None

    # --- Type contracts + null handling ---------------------------------
    for col in STANDARD_COLUMNS:
        if col in LIST_FIELDS:
            df[col] = df[col].apply(
                lambda v: [str(x) for x in v] if isinstance(v, list) else ([] if v is None or v == "" or (isinstance(v, float) and pd.isna(v)) else [_clean_str(v)])
            )
        elif col in INT_FIELDS:
            df[col] = df[col].apply(_int_or_zero)

    # PY: strict numeric year; drop (and count) rows without one.
    years = df["PY"].apply(lambda v: v if isinstance(v, int) else _year(v))
    dropped_no_year = int(years.isna().sum())
    df = df.loc[years.notna()].copy()
    df["PY"] = years.loc[df.index].astype(int)
    df = df.reset_index(drop=True)

    # Remaining scalar columns: plain stripped strings, '' for missing.
    scalar_cols = [c for c in STANDARD_COLUMNS if c not in LIST_FIELDS and c not in INT_FIELDS and c != "PY"]
    for col in scalar_cols:
        df[col] = df[col].apply(_as_text)

    # Provenance column, explicitly set as required by the glossary.
    df["DB"] = source

    df = df[STANDARD_COLUMNS]

    report = {
        "rows_in": len(records),
        "rows_out": len(df),
        "dropped_no_year": dropped_no_year,
    }
    return df, report
