import pandas as pd

df = pd.read_csv("dataset/OpenStack_2k.log_structured.csv")
with open("sample.log", "w", encoding="utf-8") as f:
    for r in df.itertuples():
        f.write(f"{r.Logrecord} {r.Date} {r.Time} {r.Pid} {r.Level} {r.Component} [{r.ADDR}] {r.Content}\n")