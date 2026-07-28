"""
CALCULATED FIELDS phase of the ETL pipeline (system derivations).

* SR / SR_FULL - the Short Reference primary key ("FirstAuthor, Year,
  Journal"). As required by the project specification this is NOT
  re-implemented here: the existing implementation already present in
  the repository (www/services/metatagextraction.py::SR) is invoked on
  the standardized DataFrame.
* AU_UN / AU1_UN - simplified affiliation (university) names derived
  from C1, needed by get_relevant_affiliations when disambiguation is
  enabled. The WoS-style "[Author List] Institution, City, Country"
  prefix is stripped and the institution segment is kept.
"""

import re

_BRACKET_PREFIX = re.compile(r"^\[.*?\]\s*")


def _institution(affiliation):
    """'[Smith J] Univ X, Dept Y, City, Country.' -> 'UNIV X'."""
    text = _BRACKET_PREFIX.sub("", str(affiliation)).strip()
    head = text.split(",")[0].strip().rstrip(".")
    return head.upper()


def add_calculated_fields(df):
    """Add SR, SR_FULL, AU_UN and AU1_UN to a standardized DataFrame.

    Args:
        df: Standardized DataFrame (output of the TRANSFORM phase). Must
            already satisfy the type contracts (AU as list[str], JI/SO
            as str, PY as int, DB set).

    Returns:
        The DataFrame with the calculated fields added.
    """
    # Reuse the existing Short Reference implementation (metatagextraction).
    from www.services.metatagextraction import SR as compute_short_reference

    df = compute_short_reference(df)

    # Affiliation (university) names for affiliation-based analyses.
    df["AU_UN"] = df["C1"].apply(
        lambda affs: [i for i in (_institution(a) for a in affs) if i] if isinstance(affs, list) else []
    )
    df["AU1_UN"] = df["AU_UN"].apply(lambda l: l[0] if l else "")

    return df
