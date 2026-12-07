from app.ml.parsers.base import LogParser, ParseResult, empty_frame, COLUMNS

r = ParseResult(df=empty_frame(), total_records=10, skipped=2)
print(COLUMNS, r.parse_rate, ParseResult(empty_frame(), 0, 0).parse_rate)
try:
    LogParser()
except TypeError as e:
    print("abstract OK:", e)