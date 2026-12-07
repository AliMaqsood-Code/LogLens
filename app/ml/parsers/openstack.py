"""Parser for OpenStack (nova) text logs, e.g. the LogHub OpenStack dataset."""
import re

import pandas as pd

from app.ml.parsers.base import COLUMNS, LogParser, ParseResult, empty_frame

# <logfile> <date> <time> <pid> <LEVEL> <component> [<request ids>] <message>
# The leading log-file name is optional so plain uploads work too.
LINE_RE = re.compile(
    r"^(?:(?P<logrecord>\S+\.log\S*)\s+)?"
    r"(?P<date>\d{4}-\d{2}-\d{2})\s+"
    r"(?P<time>\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s+"
    r"(?P<pid>\d+)\s+"
    r"(?P<level>[A-Z]+)\s+"
    r"(?P<component>\S+)\s*"
    r"(?:\[(?P<addr>[^\]]*)\]\s*)?"
    r"(?P<content>.*)$"
)

SLOW_REQUEST_SECONDS = 0.5
DETECT_SAMPLE_LINES = 50

_UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
_HEX32 = re.compile(r"\b[0-9a-f]{32,}\b")
_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_STATUS = re.compile(r"status:\s*(\d{3})")
_REQ_TIME = re.compile(r"time:\s*(\d+(?:\.\d+)?)\s*$")
_PATH = re.compile(r"(?:/[\w.\-]+){2,}")
_NUM = re.compile(r"\b\d+(?:\.\d+)?\b")
_NON_WORD = re.compile(r"[^a-z0-9_ ]+")


def normalize_content(content: str) -> str:
    """Mask variable parts (ids, IPs, paths, numbers) so similar events look alike.

    HTTP status codes are kept as tokens (status_404) and request latency becomes
    a coarse token (req_slow / req_ok), because both carry signal that plain
    number-masking would erase.
    """
    s = str(content).lower()
    s = _REQ_TIME.sub(
        lambda m: " req_slow " if float(m.group(1)) > SLOW_REQUEST_SECONDS else " req_ok ", s
    )
    s = _STATUS.sub(lambda m: f" status_{m.group(1)} ", s)
    s = _UUID.sub(" uuidtok ", s)
    s = _HEX32.sub(" hashtok ", s)
    s = _IP.sub(" iptok ", s)
    s = _PATH.sub(" pathtok ", s)
    s = _NUM.sub(" numtok ", s)
    s = _NON_WORD.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


class OpenStackParser(LogParser):
    name = "openstack"
    label = "OpenStack (nova)"
    extensions = (".log", ".txt")

    def detect(self, sample: str) -> float:
        lines = [l.strip() for l in sample.splitlines() if l.strip()][:DETECT_SAMPLE_LINES]
        if not lines:
            return 0.0
        return sum(1 for l in lines if LINE_RE.match(l)) / len(lines)

    def parse(self, text: str) -> ParseResult:
        rows, total = [], 0
        for line_no, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            total += 1
            m = LINE_RE.match(line.strip())
            if not m:
                continue
            g = m.groupdict()
            rows.append(
                {
                    "line_no": line_no,
                    "logged_at": f"{g['date']} {g['time']}",
                    "level": g["level"],
                    "component": g["component"],
                    "content": g["content"],
                    "raw": line.rstrip("\r\n"),
                }
            )
        if not rows:
            return ParseResult(empty_frame(), total, total)
        df = pd.DataFrame(rows, columns=COLUMNS)
        df["logged_at"] = pd.to_datetime(df["logged_at"], errors="coerce")
        return ParseResult(df, total, total - len(rows))

    def build_text(self, df: pd.DataFrame) -> pd.Series:
        """Model input: component name + normalised message."""
        comp = df["component"].astype(str).str.replace(".", " ", regex=False).str.lower()
        return comp + " " + df["content"].map(normalize_content)


def load_structured_csv(path: str) -> pd.DataFrame:
    """Load a LogHub OpenStack *_structured.csv into the common column layout (for training)."""
    src = pd.read_csv(path)
    raw = (
        src["Logrecord"].astype(str) + " " + src["Date"] + " " + src["Time"] + " "
        + src["Pid"].astype(str) + " " + src["Level"] + " " + src["Component"]
        + " [" + src["ADDR"].astype(str) + "] " + src["Content"]
    )
    df = pd.DataFrame(
        {
            "line_no": src["LineId"],
            "logged_at": pd.to_datetime(src["Date"] + " " + src["Time"], errors="coerce"),
            "level": src["Level"],
            "component": src["Component"],
            "content": src["Content"],
            "raw": raw,
        }
    )
    return df[COLUMNS]