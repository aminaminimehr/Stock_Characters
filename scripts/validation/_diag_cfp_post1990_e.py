"""Step E: where do the datashare rows outside the active CRSP universe sit, and is the month alignment right?
Run _diag_cfp_extract.py first.
"""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

TMP = Path(tempfile.gettempdir())
CACHE = Path(r"Stock_Characters\dl_blt_Characters\outputs\cache")

ds = pd.read_parquet(TMP / "_diag_cfp_ds.parquet")
pan = pd.read_parquet(TMP / "_diag_cfp_pan.parquet")
act = pd.read_parquet(CACHE / "annual_60_hxz_active_universe.parquet")
act["permno"] = act["permno"].astype("int64")
act = act.rename(columns={"signal_yyyymm": "month"}).drop_duplicates()
act["mi"] = act["month"] // 100 * 12 + act["month"] % 100
life = act.groupby("permno")["mi"].agg(first_mi="min", last_mi="max").reset_index()

ds = ds[(ds["month"] >= 199001) & (ds["month"] <= 201812)].copy()
ds["mi"] = ds["month"] // 100 * 12 + ds["month"] % 100
x = ds.merge(act[["permno", "mi"]].assign(active=True), on=["permno", "mi"], how="left").merge(life, on="permno", how="left")
x["active"] = x["active"].eq(True)
out = x[~x["active"]]
pos = np.select(
    [out["last_mi"].isna(), out["mi"] == out["last_mi"] + 1, out["mi"] > out["last_mi"] + 1, out["mi"] < out["first_mi"]],
    ["permno never in universe", "exactly 1 month after last CRSP month", "2+ months after last CRSP month",
     "before first CRSP month"],
    "gap inside CRSP life",
)
print("=== datashare rows (1990-2018) outside the active universe: position ===")
print(pd.Series(pos).value_counts().to_string())

# first datashare month of a permno relative to its first CRSP month
first_ds = ds.groupby("permno")["mi"].min().rename("ds_first")
last_ds = ds.groupby("permno")["mi"].max().rename("ds_last")
z = life.join(first_ds, on="permno").join(last_ds, on="permno").dropna()
z = z[(z["first_mi"] > 1990 * 12 + 1) & (z["last_mi"] < 2018 * 12 + 12)]
print("\ndatashare first month minus first CRSP month (stocks listed and delisted inside 1990-2018):")
print((z["ds_first"] - z["first_mi"]).clip(-3, 6).value_counts().sort_index().to_string())
print("datashare last month minus last CRSP month:")
print((z["ds_last"] - z["last_mi"]).clip(-6, 3).value_counts().sort_index().to_string())

# alignment check with a fast-moving characteristic
print("\n=== mom1m: pooled Spearman, datashare month t vs panel signal month t+k ===")
p = pan[["permno", "month", "mom1m"]].dropna()
p["mi"] = p["month"] // 100 * 12 + p["month"] % 100
d = ds[["permno", "mi", "mom1m"]].dropna()
for k in (-1, 0, 1):
    q = p.assign(mi=p["mi"] - k)
    j = d.merge(q[["permno", "mi", "mom1m"]], on=["permno", "mi"], suffixes=("_ds", "_pan"))
    print(f"  k={k:+d}: n={len(j):,}  spearman={j['mom1m_ds'].corr(j['mom1m_pan'], method='spearman'):.4f}")
