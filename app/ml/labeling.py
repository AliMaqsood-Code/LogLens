"""Rule-based anomaly labels (proof of concept), one rule set per log format.

The sample datasets have no ground-truth anomaly labels, so a line is labelled
anomalous when ANY rule of its format fires. The names of the rules that fired
are kept per line (`reasons`) so the Anomaly Explorer can show *why* a line was
flagged. Replace these with real labels once the full LogHub datasets are used.
"""
import re
from typing import Callable, Dict

import pandas as pd

from app.ml.parsers.openstack import SLOW_REQUEST_SECONDS

# ---------------------------------------------------------------- OpenStack
_BAD_LEVELS = {"WARNING", "WARN", "ERROR", "CRITICAL", "FATAL"}
_KEYWORDS = re.compile(
    r"\b(?:error|fail(?:ed|ure)?|exception|traceback|timeout|timed out|unable|denied|"
    r"refused|critical|did not match)\b",
    re.IGNORECASE,
)
_STATUS = re.compile(r"status:\s*(\d{3})")
_TIME = re.compile(r"time:\s*([\d.]+)\s*$")


def openstack_rules(df: pd.DataFrame) -> pd.DataFrame:
    """One boolean column per rule; True where the rule fires for that row."""
    content = df["content"].astype(str)
    status = pd.to_numeric(content.str.extract(_STATUS)[0], errors="coerce")
    elapsed = pd.to_numeric(content.str.extract(_TIME)[0], errors="coerce")
    return pd.DataFrame(
        {
            "bad_level": df["level"].astype(str).str.upper().isin(_BAD_LEVELS),
            "http_error": status >= 400,
            "slow_request": elapsed > SLOW_REQUEST_SECONDS,
            "error_keyword": content.str.contains(_KEYWORDS, regex=True),
        }
    )


# ----------------------------------------------------------------- registry
# Each rule function takes a parsed DataFrame and returns boolean columns.
RULESETS: Dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "openstack": openstack_rules,
}


def apply_rules(df: pd.DataFrame, log_format: str = "openstack") -> pd.DataFrame:
    """Return a copy of df with `label` (0/1) and `reasons` (comma-separated rule names)."""
    if log_format not in RULESETS:
        raise ValueError(
            f"No labeling rules for format '{log_format}'. Available: {', '.join(RULESETS)}"
        )
    out = df.copy()
    if df.empty:
        out["label"] = pd.Series(dtype=int)
        out["reasons"] = pd.Series(dtype=str)
        return out

    fired = RULESETS[log_format](df).fillna(False).astype(bool)
    out["label"] = fired.any(axis=1).astype(int)
    out["reasons"] = fired.apply(lambda r: ",".join(c for c in fired.columns if r[c]), axis=1)
    return out