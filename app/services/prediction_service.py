"""Turns an uploaded log file's text into scored, labelled log entries."""
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd

from app.ml.labeling import RULESETS, apply_rules
from app.ml.parsers.base import empty_frame
from app.ml.parsers.registry import DETECT_SAMPLE_CHARS, detect_format, get_parser

MODELS_DIR = Path(__file__).resolve().parents[2] / "trained_models"
DEFAULT_ALGO = "logreg"


class AnalysisError(Exception):
    """Base class for problems the API should report to the user."""


class FormatNotRecognized(AnalysisError):
    pass


class NoValidLines(AnalysisError):
    pass


class ModelNotFound(AnalysisError):
    pass


@dataclass
class AnalysisResult:
    df: pd.DataFrame        # parsed columns + label, score, reasons, event_pattern
    log_format: str         # parser name that was used
    format_score: float     # how well the file matched that format (0-1)
    model: dict             # metadata of the model that scored the file
    total_records: int      # non-blank lines / events found
    skipped: int            # records that could not be parsed

    @property
    def summary(self) -> dict:
        return summarize(self.df)


@lru_cache(maxsize=8)
def load_model(log_format: str, algo: str):
    """Load a trained pipeline once and reuse it for every request."""
    path = MODELS_DIR / f"{log_format}_{algo}.joblib"
    if not path.exists():
        raise ModelNotFound(
            f"No trained '{algo}' model for format '{log_format}'. "
            f"Run: python -m app.ml.train --format {log_format}"
        )
    return joblib.load(path)


def model_meta(log_format: str, algo: str) -> dict:
    path = MODELS_DIR / f"{log_format}_{algo}.json"
    if path.exists():
        return json.loads(path.read_text())
    return {"name": f"{algo} ({log_format})", "log_format": log_format, "algo_key": algo}


def list_models() -> list:
    """Metadata of every trained model found in trained_models/."""
    return [json.loads(p.read_text()) for p in sorted(MODELS_DIR.glob("*_*.json"))
            if p.name != "metrics.json"]


def analyze_text(text: str, log_format: Optional[str] = None,
                 algo: str = DEFAULT_ALGO) -> AnalysisResult:
    """Detect (or use the given) format, parse, score and explain every entry."""
    if log_format:
        parser = get_parser(log_format)                       # may raise UnknownFormatError
        format_score = parser.detect(text[:DETECT_SAMPLE_CHARS])
    else:
        parser, format_score = detect_format(text)
        if parser is None:
            raise FormatNotRecognized(
                "Could not recognise the log format of this file. "
                "Pick the format manually or check that the file is a supported log."
            )

    parsed = parser.parse(text)
    if parsed.df.empty:
        raise NoValidLines(f"No valid {parser.label} entries were found in this file.")

    df = parsed.df.copy()
    features = parser.build_text(df)
    model = load_model(parser.name, algo)

    df["score"] = model.predict_proba(features)[:, 1].round(4)
    df["label"] = model.predict(features).astype(int)
    df["event_pattern"] = features
    # `reasons` = which labeling rules the line also triggers (empty if only the model flagged it)
    df["reasons"] = apply_rules(df, parser.name)["reasons"] if parser.name in RULESETS else ""

    return AnalysisResult(df, parser.name, round(format_score, 3),
                          model_meta(parser.name, algo), parsed.total_records, parsed.skipped)


def summarize(df: pd.DataFrame) -> dict:
    total = int(len(df))
    anomalies = int(df["label"].sum()) if total else 0
    return {
        "total": total,
        "anomalies": anomalies,
        "normal": total - anomalies,
        "anomaly_percent": round(100 * anomalies / total, 2) if total else 0.0,
    }


def analyze_lines(lines) -> pd.DataFrame:
    """Backward-compatible wrapper for the current upload route (removed when it is rewritten)."""
    try:
        return analyze_text("\n".join(lines)).df
    except (FormatNotRecognized, NoValidLines):
        return empty_frame()