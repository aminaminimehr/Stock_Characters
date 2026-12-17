"""Step B: characterise the three pieces of the post-1990 cfp availability mismatch.

A. panel-only, datashare has no row     -> where is the month relative to the stock's CRSP life?
B. panel-only, datashare row but no annual data -> by year; position relative to datashare's annual run
C. datashare-only                        -> does the panel have a row / other annual data?
Run _diag_cfp_extract.py first.
"""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

TMP = Path(tempfile.gettempdir())
ACTIVE = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_60_hxz_active_universe.parquet"
MSF = r"Stock_Characters\dl_blt_Characters\outputs\cache\excess_msf.parquet"

ds = pd.read_parquet(TMP / "_diag_cfp_ds.parquet")
pan = pd.read_parquet(TMP / "_diag_cfp_pan.parquet")
act = pd.read_parquet(ACTIVE)
act["permno"] = act["permno"].astype("int64")
act = act.rename(columns={"signal_yyyymm": "month"}).drop_duplicates()
life = act.groupby("permno")["month"].agg(first_active="min", last_active="max").reset_index()
act["active"] = True

m = ds.merge(pan, on=["permno", "month"], how="outer", suffixes=("_ds", "_pan"), indicator=True)
m = m.merge(act, on=["permno", "month"], how="left").merge(life, on="permno", how="left")
m["active"] = m["active"].eq(True)
m = m[(m["month"] >= 196501) & (m["month"] <= 202112)].copy()
m["year"] = m["month"] // 100
m["mi"] = m["year"] * 12 + m["month"] % 100
pd.set_option("display.width", 250)

ds_row = m["_merge"] != "right_only"
d = m["cfp_ds"].notna()
p = m["cfp_pan"].notna()
post = (m["year"] >= 1990) & (m["year"] <= 2018)
ANN = ["ep", "sp", "lev", "currat", "age", "agr", "depr"]
ds_any_annual = m[[f"{c}_ds" for c in ANN]].notna().any(axis=1)
pan_any_annual = m[[f"{c}_pan" for c in ANN]].notna().any(axis=1)

# ---------------------------------------------------------------- A
A = p & ~ds_row & post
a = m[A]
last_mi = a["last_active"] // 100 * 12 + a["last_active"] % 100
first_mi = a["first_active"] // 100 * 12 + a["first_active"] % 100
where = np.select(
    [a["active"], a["last_active"].isna(), a["mi"] > last_mi, a["mi"] < first_mi],
    ["active in CRSP that month", "permno never in exchcd 1-3 universe", "after last CRSP month (delisted)",
     "before first CRSP month"],
    "gap inside CRSP life",
)
print(f"=== A. 1990-2018 panel-only cfp with NO datashare row: {A.sum():,} firm-months ===")
print(pd.Series(where).value_counts().to_string())
after = a[a["mi"] > last_mi]
gap = (after["mi"] - last_mi[after.index])
print("\nmonths since the stock's last CRSP month (delisted rows):")
print(gap.describe()[["min", "25%", "50%", "75%", "max"]].to_string())
print("\nwhat else does the panel carry on those delisted rows? (share non-null)")
for c in ["excess_return", "mvel1_pan", "mom1m_pan", "ep_pan", "age_pan", "cfp_ia_pan", "cfp_ia_60_hxz", "bm_60_hxz"]:
    if c in after.columns:
        print(f"  {c:16s} {after[c].notna().mean():6.1%}")

# ---------------------------------------------------------------- B
B = p & ds_row & ~d & ~ds_any_annual
print("\n=== B. panel-only cfp where datashare has the row but NO annual characteristic: firm-months per month, by year ===")
by_year = (B.groupby(m["year"]).sum() / m.groupby("year")["month"].nunique()).round(0).astype(int)
print(by_year.loc[1990:].to_string())
print("\nby month, 2018-2021 (B count | datashare rows with any annual char | datashare rows):")
late = m[m["year"] >= 2018]
print(pd.DataFrame({
    "B": B[late.index].groupby(late["month"]).sum(),
    "ds_any_annual": ds_any_annual[late.index].groupby(late["month"]).sum(),
    "ds_rows": ds_row[late.index].groupby(late["month"]).sum(),
    "pan_cfp": p[late.index].groupby(late["month"]).sum(),
}).iloc[::2].to_string())

# position of the B months relative to datashare's own annual-data months for that permno
dsa = m.loc[ds_any_annual, ["permno", "mi"]].groupby("permno")["mi"].agg(ds_first="min", ds_last="max")
b = m[B & post].join(dsa, on="permno")
pos = np.select(
    [b["ds_first"].isna(), b["mi"] < b["ds_first"], b["mi"] > b["ds_last"]],
    ["datashare never has annual data for this permno", "before datashare's first annual month",
     "after datashare's last annual month"],
    "inside datashare's annual run (hole)",
)
print(f"\n1990-2018 B firm-months: {len(b):,}")
print(pd.Series(pos).value_counts().to_string())
lead = b[b["mi"] < b["ds_first"]]
print("months until datashare's first annual month (for the 'before' group):")
print((lead["ds_first"] - lead["mi"]).describe()[["min", "25%", "50%", "75%", "max"]].to_string())

# ---------------------------------------------------------------- C
C = d & ~p & post
c = m[C]
print(f"\n=== C. 1990-2018 datashare-only cfp: {C.sum():,} firm-months ===")
kind = np.select(
    [c["_merge"] == "left_only", ~pan_any_annual[c.index]],
    ["panel has no row", "panel row, no annual characteristic at all"],
    "panel row with other annual chars, cfp missing",
)
print(pd.Series(kind).value_counts().to_string())
print("in active exchcd-1-3 universe:", f"{c['active'].mean():.1%}")
msf = pd.read_parquet(MSF, columns=["permno", "date", "exchcd", "shrcd"])
msf["month"] = msf["date"].dt.year * 100 + msf["date"].dt.month
msf = msf.drop_duplicates(["permno", "month"])
c2 = c.merge(msf[["permno", "month", "exchcd", "shrcd"]], on=["permno", "month"], how="left")
print("\nshrcd of datashare-only rows (top):")
print(c2["shrcd"].value_counts(dropna=False).head(8).to_string())
print("\nexchcd of datashare-only rows:")
print(c2["exchcd"].value_counts(dropna=False).head(6).to_string())
pana = m.loc[pan_any_annual, ["permno", "mi"]].groupby("permno")["mi"].agg(pan_first="min", pan_last="max")
c3 = c.join(pana, on="permno")
pos = np.select(
    [c3["pan_first"].isna(), c3["mi"] < c3["pan_first"], c3["mi"] > c3["pan_last"]],
    ["panel never has annual data for this permno", "before panel's first annual month", "after panel's last annual month"],
    "inside panel's annual run (hole)",
)
print("\nposition relative to the panel's own annual-data months:")
print(pd.Series(pos).value_counts().to_string())
print("\ndistinct permnos:", c["permno"].nunique())
