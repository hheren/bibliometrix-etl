"""
Single entry point of the ETL pipeline (the convert2df() equivalent).

`convert2df(filepath, source)` chains the four phases:

    EXTRACT  (extract.py)   raw file -> list[dict], typeless
    TRANSFORM(transform.py) rename via mapping dicts + type contracts
    DERIVE   (derive.py)    SR / SR_FULL / AU_UN calculated fields
    VALIDATE (validate.py)  schema + type contract enforcement

and returns a standardized in-memory DataFrame. `to_standard_csv` /
`read_standard_csv` serialize that frame to a flat CSV using the ";"
delimiter for multi-value fields, preserving the type contracts on
round-trip.
"""

import logging

import pandas as pd

from .extract import extract, is_supported, normalize_source, UnsupportedSourceError
from .transform import transform
from .derive import add_calculated_fields
from .validate import validate_dataframe
from .mappings import CSV_LIST_DELIMITER, INT_FIELDS, LIST_FIELDS, YEAR_FIELD

logger = logging.getLogger("bibliometrix.etl")


def convert2df(filepath, source, file_type=None, strict=True):
    """Convert a raw bibliographic export into the standardized DataFrame.

    Args:
        filepath: Path to the raw file (Scopus .csv, Dimensions .xlsx,
            PubMed .txt, WoS .txt/.ciw).
        source: Database name; any alias accepted (e.g. 'scopus',
            'SCOPUS', 'wos', 'web_of_science').
        file_type: Optional extension override when the file name does
            not carry the original extension (dashboard temp uploads).
        strict: Run the validation phase in strict mode (default True).

    Returns:
        A pandas DataFrame that satisfies the Target Schema and its type
        contracts (see mappings.py).

    Raises:
        UnsupportedSourceError: Unknown source / unsupported file type.
        ValueError: Empty input or validation failure.
    """
    records, canonical = extract(filepath, source, file_type)
    df, report = transform(records, canonical)
    if df.empty:
        raise ValueError(
            f"No usable records: {report['rows_in']} read, "
            f"{report['dropped_no_year']} dropped for missing publication year."
        )
    if report["dropped_no_year"]:
        logger.warning(
            "%s: dropped %d record(s) without a parseable publication year",
            canonical, report["dropped_no_year"],
        )
    df = add_calculated_fields(df)
    validate_dataframe(df, strict=strict)
    logger.info(
        "%s: standardized %d/%d records into %d columns",
        canonical, report["rows_out"], report["rows_in"], df.shape[1],
    )
    return df


def to_standard_csv(df, path, delimiter=CSV_LIST_DELIMITER):
    """Serialize a standardized DataFrame to a flat CSV file.

    Multi-value fields are joined with the standard ";" delimiter so the
    file stays a plain, one-row-per-document CSV.
    """
    flat = df.copy()
    for col in flat.columns:
        if col in LIST_FIELDS:
            flat[col] = flat[col].apply(
                lambda v: delimiter.join(v) if isinstance(v, list) else ""
            )
    flat.to_csv(path, index=False)
    return path


def read_standard_csv(path, delimiter=CSV_LIST_DELIMITER):
    """Load a CSV produced by to_standard_csv, restoring the type contracts.

    List fields are split back into list[str]; TC and PY are restored to
    int; scalar blanks come back as '' (never NaN).
    """
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for col in df.columns:
        if col in LIST_FIELDS:
            df[col] = df[col].apply(
                lambda v: [i.strip() for i in v.split(delimiter) if i.strip()] if v else []
            )
        elif col in INT_FIELDS or col == YEAR_FIELD:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    return df
