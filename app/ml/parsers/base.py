"""Shared contract that every log-format parser follows."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

import pandas as pd

# Every parser must output a DataFrame with exactly these columns.
COLUMNS = ["line_no", "logged_at", "level", "component", "content", "raw"]


def empty_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUMNS)


@dataclass
class ParseResult:
    df: pd.DataFrame      # parsed entries (columns = COLUMNS)
    total_records: int    # non-blank lines / JSON events found in the input
    skipped: int          # records that could not be parsed

    @property
    def parse_rate(self) -> float:
        if self.total_records == 0:
            return 0.0
        return (self.total_records - self.skipped) / self.total_records


class LogParser(ABC):
    name: str = ""            # short id, e.g. "openstack"
    label: str = ""           # display name, e.g. "OpenStack (nova)"
    extensions: tuple = ()    # accepted upload extensions, e.g. (".log", ".txt")

    @abstractmethod
    def detect(self, sample: str) -> float:
        """Return 0.0-1.0: how well `sample` (the start of a file) matches this format."""

    @abstractmethod
    def parse(self, text: str) -> ParseResult:
        """Parse the full file text into a ParseResult."""

    @abstractmethod
    def build_text(self, df: pd.DataFrame) -> pd.Series:
        """Model input text for each parsed row (format-specific)."""