"""
VALIDATION phase of the ETL pipeline.

Programmatically verifies, before the DataFrame is released, that:

1. every mandatory column of the Target Schema exists;
2. no NaN/None value remains anywhere;
3. multi-value columns are correctly typed as list[str];
4. TC and PY respect their numeric contracts.

`validate_dataframe(df)` returns a ValidationReport; with strict=True it
raises ValueError when the contract is violated, so a malformed frame
can never reach the analytical functions silently.
"""

import numpy as np
import pandas as pd

from .mappings import INT_FIELDS, LIST_FIELDS, MANDATORY_COLUMNS, YEAR_FIELD


class ValidationReport:
    """Outcome of a validation run.

    Attributes:
        errors: list of human-readable contract violations (empty = valid).
        stats: quick descriptive counters of the validated frame.
    """

    def __init__(self):
        self.errors = []
        self.stats = {}

    @property
    def ok(self):
        """True when no contract violation was found."""
        return not self.errors

    def __repr__(self):
        status = "OK" if self.ok else f"{len(self.errors)} error(s)"
        return f"<ValidationReport {status} stats={self.stats}>"


def validate_dataframe(df, strict=True):
    """Validate a standardized DataFrame against the Target Schema.

    Args:
        df: DataFrame produced by the TRANSFORM (+ derive) phases.
        strict: When True (default) raise ValueError on any violation.

    Returns:
        ValidationReport with errors (if any) and summary statistics.

    Raises:
        ValueError: If strict is True and the frame violates the schema.
    """
    report = ValidationReport()

    # 1. Mandatory columns must exist.
    missing = [c for c in MANDATORY_COLUMNS if c not in df.columns]
    if missing:
        report.errors.append(f"Missing mandatory columns: {missing}")

    present = [c for c in MANDATORY_COLUMNS if c in df.columns]

    # 2. No NaN / None anywhere (list cells are checked item by item).
    for col in present:
        series = df[col]
        if col in LIST_FIELDS:
            bad = series.apply(
                lambda v: not isinstance(v, list)
                or any(x is None or (isinstance(x, float) and pd.isna(x)) for x in v)
            )
            if bad.any():
                report.errors.append(
                    f"Column {col}: {int(bad.sum())} row(s) are not clean list[str]"
                )
            not_str = series.apply(
                lambda v: isinstance(v, list) and any(not isinstance(x, str) for x in v)
            )
            if not_str.any():
                report.errors.append(
                    f"Column {col}: {int(not_str.sum())} row(s) contain non-string items"
                )
        else:
            n_nan = int(series.isna().sum())
            if n_nan:
                report.errors.append(f"Column {col}: {n_nan} NaN/None value(s) remain")

    # 3. Numeric contracts.
    for col in INT_FIELDS | {YEAR_FIELD}:
        if col in df.columns and len(df):
            if not pd.api.types.is_integer_dtype(df[col]):
                report.errors.append(f"Column {col}: expected integer dtype, got {df[col].dtype}")

    if YEAR_FIELD in df.columns and len(df):
        years = df[YEAR_FIELD]
        if pd.api.types.is_integer_dtype(years):
            bad_year = ~years.astype(int).between(1800, 2100)
            if bad_year.any():
                report.errors.append(
                    f"Column PY: {int(bad_year.sum())} value(s) outside 1800-2100"
                )

    # 4. Provenance must be explicitly set.
    if "DB" in df.columns and len(df) and (df["DB"].astype(str).str.strip() == "").any():
        report.errors.append("Column DB: empty provenance value(s)")

    report.stats = {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "year_range": (
            [int(df[YEAR_FIELD].min()), int(df[YEAR_FIELD].max())]
            if YEAR_FIELD in df.columns and len(df) and pd.api.types.is_integer_dtype(df[YEAR_FIELD])
            else None
        ),
        "empty_AU": int(df["AU"].apply(lambda v: isinstance(v, list) and not v).sum()) if "AU" in df.columns else None,
    }

    if strict and not report.ok:
        raise ValueError("Standardized DataFrame failed validation:\n- " + "\n- ".join(report.errors))
    return report
