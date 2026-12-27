"""Small data file for the page, built from outputs/."""
import json, pandas as pd
R = json.load(open("outputs/results.json")); d = pd.read_csv("outputs/daily.csv", parse_dates=["day"]); m = d[d.platform == "mobile"].copy()
for c in ("stopped_at_six", "activated", "past_six"): m["k_"+c] = m[c]*m.n
w = m[(m.day >= "2018-09-03") & (m.day <= "2018-12-30")].set_index("day").resample("W-SUN")[["n", "k_stopped_at_six", "k_activated"]].sum()
wall = [[str((i-pd.Timedelta(days=6)).date()), round(100*r.k_stopped_at_six/r.n, 1), round(100*r.k_activated/r.n, 1)] for i, r in w.iterrows()]
j = m[(m.day >= "2019-06-03") & (m.day <= "2019-08-06")]; pay = {x["day"]: x["n"] for x in R["payments_per_day"]}
july = [[str(r.day.date()), round(100*r.activated, 1), pay.get(str(r.day.date()), 0)] for r in j.itertuples()]
f = lambda b: {k: [round(100*v["before"], 1), round(100*v["after"], 1), round(100*v["change"], 1), round(100*v["ci"][0], 1), round(100*v["ci"][1], 1)] for k, v in R[b]["metrics"].items()}
out = {"wall": wall, "july": july, "w": f("wall_mobile"), "b": f("break_mobile"), "alerts": R["alerts"]}
json.dump(out, open("docs/data.json", "w"), separators=(",", ":")); print(len(json.dumps(out))); print(json.dumps(out, separators=(",", ":")))
