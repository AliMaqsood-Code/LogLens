"""Registry of supported log formats: lookup and automatic detection."""
from typing import Optional, Tuple

from app.ml.parsers.base import LogParser
from app.ml.parsers.openstack import OpenStackParser

# Add new parsers here. Order does not matter: the best detect() score wins.
PARSERS = {p.name: p for p in (OpenStackParser(),)}

DETECT_SAMPLE_CHARS = 20_000   # only the start of a file is used for detection
MIN_DETECT_SCORE = 0.6         # below this, no format is considered a match


class UnknownFormatError(ValueError):
    """Raised when a requested log format is not registered."""


def get_parser(name: str) -> LogParser:
    try:
        return PARSERS[name]
    except KeyError:
        raise UnknownFormatError(
            f"Unknown log format '{name}'. Supported: {', '.join(PARSERS)}"
        ) from None


def detect_format(text: str) -> Tuple[Optional[LogParser], float]:
    """Return (best matching parser, its score), or (None, best score) if nothing fits."""
    sample = text[:DETECT_SAMPLE_CHARS]
    best, best_score = None, 0.0
    for parser in PARSERS.values():
        score = parser.detect(sample)
        if score > best_score:
            best, best_score = parser, score
    if best is None or best_score < MIN_DETECT_SCORE:
        return None, best_score
    return best, best_score


def list_formats() -> list:
    return [
        {"name": p.name, "label": p.label, "extensions": list(p.extensions)}
        for p in PARSERS.values()
    ]


def allowed_extensions() -> tuple:
    return tuple(sorted({ext for p in PARSERS.values() for ext in p.extensions}))