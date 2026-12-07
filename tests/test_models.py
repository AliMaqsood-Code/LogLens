import joblib
from app.ml.parsers.openstack import OpenStackParser, load_structured_csv

df = load_structured_csv("dataset/OpenStack_2k.log_structured.csv")
p = OpenStackParser()
text = p.build_text(p.parse("\n".join(df["raw"])).df)

for algo in ("logreg", "svm", "rf"):
    m = joblib.load(f"trained_models/openstack_{algo}.joblib")
    print(algo, "flagged:", int(m.predict(text).sum()))