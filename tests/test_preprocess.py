from app.ml import preprocess as old
from app.ml.parsers.openstack import OpenStackParser, load_structured_csv

p = OpenStackParser()
csv = "dataset/OpenStack_2k.log_structured.csv"
new_df = load_structured_csv(csv)
old_df = old.load_structured_csv(csv)

print("columns:", list(new_df.columns))
print("text identical (csv path):", (p.build_text(new_df).values == old.build_text(old_df).values).all())

text = "\n".join(new_df["raw"])
res = p.parse(text)
print("parsed:", len(res.df), "skipped:", res.skipped, "rate:", res.parse_rate)
print("text identical (raw path):", (p.build_text(res.df).values == old.build_text(old_df).values).all())
print("detect openstack:", p.detect(text[:5000]))
print("detect json:", p.detect('{"Records": [{"eventName": "ConsoleLogin"}]}'))

mixed = text.splitlines()[0] + "\nthis is not a log line\n\n" + text.splitlines()[1]
r = p.parse(mixed)
print("mixed ->", len(r.df), r.total_records, r.skipped, r.df["line_no"].tolist())