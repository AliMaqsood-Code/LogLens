from app.services import prediction_service as ps
from app.ml.parsers.openstack import load_structured_csv

text = "\n".join(load_structured_csv("dataset/OpenStack_2k.log_structured.csv")["raw"])

r = ps.analyze_text(text)
print("format:", r.log_format, r.format_score, "| model:", r.model["name"])
print("summary:", r.summary)
print("model-only flags (no rule):", int(((r.df.label == 1) & (r.df.reasons == "")).sum()))
for a in ("svm", "rf"):
    print(a, ps.analyze_text(text, log_format="openstack", algo=a).summary["anomalies"])

for label, fn in [("garbage", lambda: ps.analyze_text("hello world\nnot a log")),
                  ("bad algo", lambda: ps.analyze_text(text, algo="xgb")),
                  ("forced fmt, junk", lambda: ps.analyze_text("junk\njunk", log_format="openstack"))]:
    try:
        fn()
    except Exception as e:
        print(f"{label}: {type(e).__name__}")