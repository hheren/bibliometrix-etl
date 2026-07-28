"""
Source-agnostic ETL pipeline for Bibliometrix-Python.

Public API:
    convert2df(filepath, source)  -> standardized DataFrame (single entry point)
    is_supported(source, name)    -> True if the ETL can handle the pair
    to_standard_csv / read_standard_csv -> flat-CSV round trip
    validate_dataframe(df)        -> schema/type-contract validation
"""

from .standardizer import (
    convert2df,
    to_standard_csv,
    read_standard_csv,
)
from .derive import add_calculated_fields
from .extract import is_supported, normalize_source, UnsupportedSourceError
from .validate import validate_dataframe, ValidationReport
from .mappings import (
    FIELD_MAPS,
    LIST_FIELDS,
    INT_FIELDS,
    MANDATORY_COLUMNS,
    STANDARD_COLUMNS,
)
