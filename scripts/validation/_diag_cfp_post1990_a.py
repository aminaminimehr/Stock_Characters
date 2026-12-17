"""Step A: who are the post-1990 panel-only cfp firm-months?

Splits them by (1) does datashare have a row for that permno-month at all, (2) is the permno-month in the
active CRSP universe, (3) does datashare have the other annual characters on that row.
Run _diag_cfp_extract.py first.
"""
import tempfile
from pathlib import Path

import pandas as pd

TMP = Path(tempfile.gettempdir())
ACTIVE = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_60_hxz_active_universe.parquet"

ds = pd.read_parquet(TMP / "_diag_cfp_ds.parquet")
pan = pd.read_parquet(TMP / "_diag_cfp_pan.parquet")
act = pd.read_parquet(ACTIVE)
act["permno"] = act["permno"].astype("int64")
act = act.rename(columns={"signal_yyyymm": "month"}).drop_duplicates()
act["active"] = True

m = ds.merge(pan, on=["permno", "month"], how="outer", suffixes=("_ds", "_pan"), indicator=True)
m = m.merge(act, on=["permno", "month"], how="left")
m["active"] = m["active"].fillna(False).astype(bool)
m = m[(m["month"] >= 196501) & (m["month"] <= 202112)]
m["period"] = pd.cut(m["month"] // 100, [1964, 1979, 1989, 1999, 2009, 2018, 2021],
                     labels=["1965-79", "1980-89", "1990-99", "2000-09", "2010-18", "2019-21"])
nm = m.groupby("period", observed=True)["month"].nunique()
pd.set_option("display.width", 250)


def per_month(mask):
    return (mask.groupby(m["period"], observed=True).sum() / nm).round(0).astype(int)


ds_row = m["_merge"] != "right_only"
pan_row = m["_merge"] != "left_only"
print("=== rows (average firms per month) ===")
print(pd.DataFrame({
    "datashare rows": per_month(ds_row),
    "panel rows": per_month(pan_row),
    "panel row, no datashare row": per_month(pan_row & ~ds_row),
    "  of which active in CRSP": per_month(pan_row & ~ds_row & m["active"]),
    "datashare row, no panel row": per_month(ds_row & ~pan_row),
    "datashare row not in active universe": per_month(ds_row & ~m["active"]),
}).T.to_string())

for c in ["cfp", "ep", "sp", "currat", "age"]:
    d = m[f"{c}_ds"].notna()
    p = m[f"{c}_pan"].notna()
    po = p & ~d
    print(f"\n=== {c}: average firms per month ===")
    out = {
        "datashare": per_month(d),
        "panel": per_month(p),
        "ds_only": per_month(d & ~p),
        "panel_only": per_month(po),
        "  A. no datashare row": per_month(po & ~ds_row),
        "     A1. not in active CRSP universe": per_month(po & ~ds_row & ~m["active"]),
        "     A2. in active CRSP universe": per_month(po & ~ds_row & m["active"]),
        "  B. datashare row, value missing": per_month(po & ds_row),
    }
    if c == "cfp":
        out["     B1. datashare ep also missing"] = per_month(po & ds_row & m["ep_ds"].isna())
        out["     B2. datashare ep present"] = per_month(po & ds_row & m["ep_ds"].notna())
        out["     B3. datashare has no annual char at all"] = per_month(
            po & ds_row & m[["ep_ds", "sp_ds", "lev_ds", "currat_ds", "age_ds", "agr_ds", "depr_ds"]].isna().all(axis=1))
    print(pd.DataFrame(out).T.to_string())
