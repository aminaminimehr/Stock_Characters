"""Step D: (1) sawtooth of the delisted carry-forward rows by calendar month, (2) their share of the panel's
annual cross-section (they enter winsorising / imputation / ranking before no-return rows are dropped),
(3) the datashare rows that the exchcd-1-3 active-universe filter would drop.
Run _diag_cfp_extract.py first.
"""
import tempfile
from pathlib import Path

import pandas as pd

TMP = Path(tempfile.gettempdir())
CACHE = Path(r"Stock_Characters\dl_blt_Characters\outputs\cache")

ds = pd.read_parquet(TMP / "_diag_cfp_ds.parquet")
pan = pd.read_parquet(TMP / "_diag_cfp_pan.parquet")
act = pd.read_parquet(CACHE / "annual_60_hxz_active_universe.parquet")
act["permno"] = act["permno"].astype("int64")
act = act.rename(columns={"signal_yyyymm": "month"}).drop_duplicates()
act["active"] = True

m = ds.merge(pan, on=["permno", "month"], how="outer", suffixes=("_ds", "_pan"), indicator=True)
m = m.merge(act, on=["permno", "month"], how="left")
m["active"] = m["active"].eq(True)
m = m[(m["month"] >= 199001) & (m["month"] <= 201812)].copy()
m["cal"] = m["month"] % 100
pd.set_option("display.width", 250)
ds_row = m["_merge"] != "right_only"
p = m["cfp_pan"].notna()
d = m["cfp_ds"].notna()
ghost = p & ~m["active"]
n_years = m["month"].floordiv(100).nunique()

print("=== (1) 1990-2018 average firms by calendar month ===")
print(pd.DataFrame({
    "datashare cfp": d.groupby(m["cal"]).sum() / n_years,
    "panel cfp": p.groupby(m["cal"]).sum() / n_years,
    "panel cfp, stock not active in CRSP": ghost.groupby(m["cal"]).sum() / n_years,
    "panel cfp, active": (p & m["active"]).groupby(m["cal"]).sum() / n_years,
}).round(0).astype(int).T.to_string())

print("\n=== (2) share of the panel's non-null cfp cross-section that is a non-active (no-return) row ===")
dec = m["month"].floordiv(1000) * 10
print(pd.DataFrame({
    "not active": ghost.groupby(dec).sum() / p.groupby(dec).sum(),
    "no excess_return": (p & m["excess_return"].isna()).groupby(dec).sum() / p.groupby(dec).sum(),
}).round(3).to_string())

print("\n=== (3) datashare rows outside the exchcd-1-3 active universe (1990-2018) ===")
x = m[ds_row & ~m["active"]]
print(f"firm-months: {len(x):,} ({len(x) / n_years / 12:.0f} per month), permnos: {x['permno'].nunique():,}")
print(f"  datashare cfp present: {x['cfp_ds'].notna().mean():.1%}   datashare mom1m present: {x['mom1m_ds'].notna().mean():.1%}")
print(f"  panel has a row: {(x['_merge'] == 'both').mean():.1%}   panel excess_return present: {x['excess_return'].notna().mean():.1%}"
      f"   panel mvel1 present: {x['mvel1_pan'].notna().mean():.1%}")
msf = pd.read_parquet(CACHE / "excess_msf.parquet", columns=["permno", "date", "exchcd", "shrcd"])
msf["month"] = msf["date"].dt.year * 100 + msf["date"].dt.month
msf = msf.drop_duplicates(["permno", "month"])
x2 = x.merge(msf[["permno", "month", "exchcd", "shrcd"]], on=["permno", "month"], how="left", indicator="in_msf")
print("  in excess_msf cache:", (x2["in_msf"] == "both").mean().round(3))
print("  exchcd:", x2["exchcd"].value_counts(dropna=False).head(6).to_dict())
