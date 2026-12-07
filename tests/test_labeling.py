from app.ml.labeling import apply_rules
from app.ml.parsers.openstack import OpenStackParser, load_structured_csv

df = load_structured_csv("dataset/OpenStack_2k.log_structured.csv")
out = apply_rules(df)
print("anomalies:", out["label"].sum())
print(out[out.label == 1]["reasons"].value_counts().head(6).to_dict())

res = OpenStackParser().parse("\n".join(df["raw"]))
print("parser path identical:", (apply_rules(res.df)["label"].values == out["label"].values).all())
print("empty:", apply_rules(res.df.iloc[0:0]).shape)
try:
    apply_rules(df, "cloudtrail")
except ValueError as e:
    print("error:", e)