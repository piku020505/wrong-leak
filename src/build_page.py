"""Writes docs/data.js from the outputs and copies the pages."""
import json
import pandas as pd

d = pd.read_csv("outputs/daily.csv")
m = d[(d.platform == "mobile") & (d.day <= "2019-11-16")].sort_values("day")
cols = ["past_six", "stopped_at_six", "activated", "back_d1_7", "paid_14d"]
rows = [" ".join([str(r["n"])] + [str(round(r[c] * r["n"])) for c in cols]) for r in m.to_dict("records")]
data = json.load(open("docs/data.json"))
data.pop("wall", None)
data["july"] = [[r[0], 0, r[2]] for r in data["july"]]
open("docs/data.js", "w").write("const DAILY='" + ";".join(rows) + "';\nconst SUMMARY=" + json.dumps(data, separators=(",", ":")) + ";\n")
open("docs/index.html", "w").write(open("src/page.html").read())
open("docs/report.html", "w").write(open("src/report.html").read())
