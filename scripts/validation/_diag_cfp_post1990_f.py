"""Step F: cfp availability under three universe rules for the panel's annual rows:
  now      - no filter (annual value carried to datadate+19 whether or not the stock still trades)
  active_t - stock in the exchcd-1-3 CRSP universe in the same month (the rule used for the *_60_hxz columns)
  active_t1- stock in the exchcd-1-3 CRSP universe in the PREVIOUS month (datashare rows run first+1 .. last+1)
Run _diag_cfp_extract.py first.
"""
import tempfile
from pathlib import Path

import pandas as pd

TMP = Path(tempfile.gettempdir())
CACHE = Path(r"Stock_Characters\dl_blt_Characters\outputs\cache")

ds = pd.read_parquet(TMP / "_diag_cfp_ds.parquet", columns=["permno", "month", "cfp", "ep"])
pan = pd.read_parquet(TMP / "_diag_cfp_pan.parquet", columns=["permno", "month", "cfp", "ep", "cfp_ia_60_hxz"])
act = pd.read_parquet(CACHE / "annual_60_hxz_active_universe.parquet")
act["permno"] = act["permno"].astype("int64")
act = act.rename(columns={"signal_yyyymm": "month"}).drop_duplicates()
nxt = act.copy()
y, mo = nxt["month"] // 100, nxt["month"] % 100
nxt["month"] = (y + (mo == 12)) * 100 + (mo % 12 + 1)  # active in month-1  <=>  (permno, month) is in `nxt`

m = ds.merge(pan, on=["permno", "month"], how="outer", suffixes=("_ds", "_pan"))
m = m.merge(act.assign(active_t=True), on=["permno", "month"], how="left")
m = m.merge(nxt.assign(active_t1=True), on=["permno", "month"], how="left")
m["active_t"] = m["active_t"].eq(True)
m["active_t1"] = m["active_t1"].eq(True)
m = m[(m["month"] >= 196501) & (m["month"] <= 202112)].copy()
m["period"] = pd.cut(m["month"] // 100, [1964, 1979, 1989, 1999, 2009, 2018, 2021],
                     labels=["1965-79", "1980-89", "1990-99", "2000-09", "2010-18", "2019-21"])
nm = m.groupby("period", observed=True)["month"].nunique()
pm = lambda s: (s.groupby(m["period"], observed=True).sum() / nm).round(0).astype(int)  # noqa: E731
pd.set_option("display.width", 250)

for c in ["cfp", "ep"]:
    d, p = m[f"{c}_ds"].notna(), m[f"{c}_pan"].notna()
    rows = {"datashare": pm(d)}
    for name, keep in [("now", p), ("active_t", p & m["active_t"]), ("active_t1", p & m["active_t1"])]:
        rows[f"{name}: panel"] = pm(keep)
        rows[f"{name}: panel_only"] = pm(keep & ~d)
        rows[f"{name}: ds_only"] = pm(d & ~keep)
    print(f"\n=== {c}: average firms per month ===")
    print(pd.DataFrame(rows).T.to_string())

d = m["cfp_ds"].notna()
h = m["cfp_ia_60_hxz"].notna()
print("\n=== cfp_ia_60_hxz as built (active_t filter) vs datashare cfp, and what active_t1 would change ===")
print(pd.DataFrame({
    "matched": pm(d & h),
    "ds_only": pm(d & ~h),
    "  ds_only rows that are active in t-1 but not t (datashare's last month)": pm(d & ~h & m["active_t1"] & ~m["active_t"]),
    "panel_only": pm(h & ~d),
    "  panel_only rows that are active in t but not t-1 (stock's first month)": pm(h & ~d & m["active_t"] & ~m["active_t1"]),
}).T.to_string())
