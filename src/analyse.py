"""Reads outputs/daily.csv and the outcomes table, writes outputs/results.json."""
import json, sys
import duckdb, numpy as np, pandas as pd

DB = sys.argv[1] if len(sys.argv) > 1 else "ednet.duckdb"
con = duckdb.connect(DB, read_only=True)
rng = np.random.default_rng(11)
METRICS = ["stopped_at_six", "past_six", "activated_24h", "practised_d1_7", "paid_14d"]

def cohort(platform, a, b):
    return con.sql(f"""select day, {','.join(m+'::int as '+m for m in METRICS)} from outcomes
        where platform='{platform}' and day between '{a}' and '{b}'""").df()

def compare(platform, pre, post, reps=2000):
    """Difference in rates. Whole days are resampled, because learners who join on the same day are not independent."""
    A, B = cohort(platform, *pre), cohort(platform, *post)
    out = {"platform": platform, "before": pre, "after": post, "n_before": len(A), "n_after": len(B), "metrics": {}}
    for m in METRICS:
        a = A.groupby("day")[m].agg(["sum", "size"]).to_numpy(); b = B.groupby("day")[m].agg(["sum", "size"]).to_numpy()
        ia = rng.integers(0, len(a), (reps, len(a))); ib = rng.integers(0, len(b), (reps, len(b)))
        d = b[ib].sum(1)[:, 0]/b[ib].sum(1)[:, 1] - a[ia].sum(1)[:, 0]/a[ia].sum(1)[:, 1]
        out["metrics"][m] = {"before": A[m].mean(), "after": B[m].mean(), "change": B[m].mean()-A[m].mean(),
                             "ci": list(np.percentile(d, [2.5, 97.5]))}
    return out

R = {}
R["wall_mobile"] = compare("mobile", ("2018-09-13", "2018-10-10"), ("2018-10-15", "2018-11-11"))
R["wall_web"] = compare("web", ("2018-09-13", "2018-10-10"), ("2018-12-03", "2018-12-30"))
R["break_mobile"] = compare("mobile", ("2019-06-20", "2019-07-02"), ("2019-07-10", "2019-08-06"))
R["break_web"] = compare("web", ("2019-06-20", "2019-07-02"), ("2019-07-10", "2019-08-06"))
R["incident_mobile"] = compare("mobile", ("2019-06-20", "2019-07-02"), ("2019-07-03", "2019-07-08"))

d = con.sql("select * from daily order by platform, day").df(); d["day"] = pd.to_datetime(d.day)
m = d[(d.platform == "mobile") & (d.day >= "2018-09-03") & (d.day <= "2019-11-17")].set_index("day")

# Placebo: the same before/after comparison on every other possible date
def step(col, w=14, num=None, den=None):
    s = {}
    for t in m.index[w:-w]:
        a, b = m.loc[t-pd.Timedelta(days=w):t-pd.Timedelta(days=1)], m.loc[t:t+pd.Timedelta(days=w-1)]
        s[t] = b[num].sum()/b[den].sum() - a[num].sum()/a[den].sum()
    return pd.Series(s)
s = step("act", num="k_act", den="n_past_six")
near = (s.index >= "2019-06-26") & (s.index <= "2019-07-16")
R["placebo"] = {"dates_tested": int(len(s)), "biggest_drop_date": str(s.idxmin().date()), "biggest_drop": s.min(),
                "drop_at_3_jul": s["2019-07-03"], "next_biggest_drop_elsewhere": s[~near].min(),
                "next_date": str(s[~near].idxmin().date())}

# Is it only a change in who was joining? Daily regression with log volume held fixed
x = m["2019-06-20":"2019-08-31"]; x = x[(x.index < "2019-07-03") | (x.index > "2019-07-08")]
X = np.c_[np.ones(len(x)), (x.index > "2019-07-08").astype(float), np.log(x.n)]; w = np.sqrt(x.n_past_six.to_numpy())
y = x.activated_if_past_six.to_numpy(); beta, *_ = np.linalg.lstsq(X*w[:, None], y*w, rcond=None)
e = (y-X@beta)*w; XtX = np.linalg.inv((X*w[:, None]).T@(X*w[:, None])); V = XtX@((X*w[:, None]*e[:, None]).T@(X*w[:, None]*e[:, None]))@XtX
R["volume_adjusted"] = {"change": beta[1], "ci": [beta[1]-1.96*V[1, 1]**.5, beta[1]+1.96*V[1, 1]**.5], "days": len(x)}

# Alert back-test: yesterday against the 28 days before it
def alert(run, z):
    hits, streak = [], 0
    for i in range(28, len(m)):
        base, t = m.iloc[i-28:i], m.iloc[i]
        p = base.k_act.sum()/base.n_past_six.sum(); r = base.k_act/base.n_past_six
        sd = max(r.std(), (p*(1-p)/t.n_past_six)**.5)
        streak = streak+1 if (t.k_act/t.n_past_six-p)/sd < -z else 0
        if streak == run: hits.append(str(m.index[i].date()))
    return hits
R["alerts"] = {f"{r}_day_z{z}": alert(r, z) for r in (1, 2) for z in (2, 2.5, 3)}

# Size: learners who finished the test but did not start, compared with the rate just before 3 July
pre = m["2019-06-20":"2019-07-02"]; base = pre.k_act.sum()/pre.n_past_six.sum()
post = m["2019-07-03":"2019-11-17"]
R["size"] = {"baseline": base, "finishers_after": int(post.n_past_six.sum()), "started_after": int(post.k_act.sum()),
             "missing_starts": base*post.n_past_six.sum()-post.k_act.sum(), "days": len(post)}
q = con.sql("""select activated_24h a, count(*) n, avg(coalesce(first_pay_ts <= first_ts+interval 14 day,false)::int) p_after, avg(practised_d1_7::int) r
  from outcomes where past_six and platform='mobile' and day between '2019-07-10' and '2019-11-03' and (first_pay_ts is null or first_practice_ts is null or first_pay_ts>first_practice_ts) group by 1 order by 1""").df()
R["starters_vs_not"] = q.to_dict("records")
R["totals"] = con.sql("select count(*) new_learners, avg(stopped_at_six::int) stopped_at_six, avg(activated_24h::int) activated from outcomes").df().to_dict("records")[0]
# steps funnel after the wall appeared
R["steps"] = con.sql("""select platform, k, count(*) filter (test_answers>=k) as n from outcomes, range(0,12) t(k)
   where day between '2018-10-15' and '2019-11-17' group by all order by platform,k""").df().to_dict("records")
# daily practice share among learners more than a week old
ex = con.sql("""select d.day, count(*) n, avg((practice>0)::int) share from user_days d join new_learners l using(user_id)
  where d.day>l.day+7 and d.day between '2019-06-10' and '2019-08-10' group by 1 order by 1""").df()
ex["day"] = ex.day.astype(str); R["older_learners"] = ex.to_dict("records")
pay = con.sql("select (ts+interval 9 hour)::date as day, count(*) n from events where action='pay' and ts between '2019-04-15' and '2019-09-15' group by 1 order by 1").df()
pay["day"] = pay.day.astype(str); R["payments_per_day"] = pay.to_dict("records")
# sample size for the fix: 50% -> 53%
p1, p2 = R["break_mobile"]["metrics"], None
b = m["2019-07-10":"2019-08-06"]; r0 = b.k_act.sum()/b.n_past_six.sum(); R["rate_after"] = r0
R["experiment"] = [{"lift": l, "per_arm": int(np.ceil((1.96+.8416)**2*(r0*(1-r0)+(r0+l)*(1-r0-l))/l**2)), "days": float(2*np.ceil((1.96+.8416)**2*(r0*(1-r0)+(r0+l)*(1-r0-l))/l**2)/b.n_past_six.mean())} for l in (.02, .03, .05, .1)]
json.dump(R, open("outputs/results.json", "w"), indent=1, default=float)
show = {k: v for k, v in R.items() if k not in ("steps", "older_learners", "payments_per_day")}
print(json.dumps(show, indent=0, default=lambda v: round(float(v), 4)))
