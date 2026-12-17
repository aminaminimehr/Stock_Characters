"""Step C: (1) why datashare loses annual data from mid-2019, (2) why ~380 permnos are datashare-only,
(3) what the active-universe filter would do to cfp availability.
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
life = act.groupby("permno")["month"].agg(first_active="min", last_active="max").reset_index()
act["active"] = True
ccm = pd.read_parquet(CACHE / "annual_ccm_links.parquet")
ccm["permno"] = ccm["permno"].astype("int64")
funda = pd.read_parquet(CACHE / "annual_funda.parquet", columns=["gvkey", "datadate", "fyear"])
funda["datadate"] = pd.to_datetime(funda["datadate"])

m = ds.merge(pan, on=["permno", "month"], how="outer", suffixes=("_ds", "_pan"), indicator=True)
m = m.merge(act, on=["permno", "month"], how="left").merge(life, on="permno", how="left")
m["active"] = m["active"].eq(True)
m = m[(m["month"] >= 196501) & (m["month"] <= 202112)].copy()
m["year"] = m["month"] // 100
pd.set_option("display.width", 250)
ds_row = m["_merge"] != "right_only"
d = m["cfp_ds"].notna()
p = m["cfp_pan"].notna()
ANN = ["ep", "sp", "lev", "currat", "age", "agr", "depr"]
ds_any = m[[f"{c}_ds" for c in ANN]].notna().any(axis=1)
pan_any = m[[f"{c}_pan" for c in ANN]].notna().any(axis=1)

# ------------------------------------------------------------------ (1) mid-2019 onward
print("=== (1) datashare from 2019: is the annual data still being refreshed? ===")
first_link = ccm.groupby("permno")["linkdt"].min().rename("first_linkdt")
x = m[ds_row & (m["month"] == 202112)].join(first_link, on="permno")
x["has_annual_ds"] = ds_any[x.index]
x["has_annual_pan"] = pan_any[x.index]
x["listed"] = pd.cut(x["first_active"] // 100, [0, 2015, 2016, 2017, 2018, 2019, 2020, 2021],
                     labels=["<=2015", "2016", "2017", "2018", "2019", "2020", "2021"])
print("datashare rows in 2021-12 by year the stock first appears in CRSP:")
print(x.groupby("listed", observed=True).agg(rows=("permno", "size"), ds_has_annual=("has_annual_ds", "sum"),
                                             panel_has_annual=("has_annual_pan", "sum")).to_string())

# age (count of Compustat years) should step up by 1 each year if new fiscal years arrive
for a, b in [(201712, 201812), (201812, 201912), (201912, 202012), (202012, 202112)]:
    ya = m.loc[m["month"] == a, ["permno", "age_ds", "age_pan", "cfp_ds"]].set_index("permno")
    yb = m.loc[m["month"] == b, ["permno", "age_ds", "age_pan", "cfp_ds"]].set_index("permno")
    j = ya.join(yb, lsuffix="_a", rsuffix="_b", how="inner")
    jd = j.dropna(subset=["age_ds_a", "age_ds_b"])
    jp = j.dropna(subset=["age_pan_a", "age_pan_b"])
    jc = j.dropna(subset=["cfp_ds_a", "cfp_ds_b"])
    print(f"{a}->{b}: datashare age +1 for {(jd['age_ds_b'] - jd['age_ds_a']).eq(1).mean():.1%} of {len(jd):,} firms"
          f" | panel age +1 for {(jp['age_pan_b'] - jp['age_pan_a']).eq(1).mean():.1%} of {len(jp):,}"
          f" | datashare cfp changed for {(~np.isclose(jc['cfp_ds_a'], jc['cfp_ds_b'])).mean():.1%}")

# latest fiscal year datashare can be using: match datashare age to the firm's Compustat count
print("\nlast month a permno has any annual characteristic in datashare (permnos still active in CRSP in 2021-12):")
last_ds = m[ds_any].groupby("permno")["month"].max().rename("last_ds_annual")
alive = life[life["last_active"] >= 202112].join(last_ds, on="permno").dropna(subset=["last_ds_annual"])
print(alive["last_ds_annual"].astype(int).value_counts().sort_index().tail(12).to_string())

# ------------------------------------------------------------------ (2) datashare-only permnos
print("\n=== (2) 1990-2018 datashare-only cfp: why does the panel have no annual data? ===")
post = (m["year"] >= 1990) & (m["year"] <= 2018)
c = m[d & ~p & post & ~pan_any].copy()
print(f"firm-months: {len(c):,}, permnos: {c['permno'].nunique()}")
in_ccm = c["permno"].isin(ccm["permno"])
print(f"permno present in the cached CCM links (linktype L*, linkprim P/C): {in_ccm.mean():.1%} of firm-months")
# for those in CCM: is there a link whose window covers a plausible datadate (month-7 .. month-19)?
cc = c.loc[in_ccm, ["permno", "month"]].merge(ccm[["permno", "gvkey", "linkdt", "linkenddt", "linkprim", "linktype"]],
                                              on="permno")
mdate = pd.to_datetime(cc["month"].astype(str), format="%Y%m") + pd.offsets.MonthEnd(0)
lo = mdate - pd.DateOffset(months=19)
hi = mdate - pd.DateOffset(months=7)
cc["window_ok"] = (cc["linkdt"].isna() | (cc["linkdt"] <= hi)) & (cc["linkenddt"].isna() | (cc["linkenddt"] >= lo))
cc["link_starts_later"] = cc["linkdt"] > hi
cc["link_ended_earlier"] = cc["linkenddt"] < lo
g = cc.groupby(["permno", "month"]).agg(window_ok=("window_ok", "any"), starts_later=("link_starts_later", "all"),
                                        ended_earlier=("link_ended_earlier", "all"))
print(f"  of those: a link covers some datadate in [month-19, month-7]: {g['window_ok'].mean():.1%}")
print(f"            every link starts after month-7 (link begins too late):  {g['starts_later'].mean():.1%}")
print(f"            every link ended before month-19:                        {g['ended_earlier'].mean():.1%}")
# when a link does cover the window, is there a funda row for that gvkey in the window?
ok = cc[cc["window_ok"]].assign(lo=lo[cc["window_ok"]], hi=hi[cc["window_ok"]])
fx = ok.merge(funda, on="gvkey")
fx = fx[(fx["datadate"] >= fx["lo"]) & (fx["datadate"] <= fx["hi"])]
has_funda = fx.drop_duplicates(["permno", "month"])
n_ok = int(g["window_ok"].sum())
print(f"  of the link-covered firm-months ({n_ok:,}): a cached funda row exists in the window for {len(has_funda) / max(n_ok, 1):.1%}")
strict = fx[(fx["linkdt"].isna() | (fx["linkdt"] <= fx["datadate"])) & (fx["linkenddt"].isna() | (fx["datadate"] <= fx["linkenddt"]))]
print(f"     ...and the link is valid AT datadate (the panel's rule) for {strict.drop_duplicates(['permno', 'month']).shape[0] / max(n_ok, 1):.1%}")

# ------------------------------------------------------------------ (3) effect of the active-universe filter
print("\n=== (3) cfp availability if the panel kept only active CRSP firm-months (average firms per month) ===")
m["period"] = pd.cut(m["year"], [1964, 1979, 1989, 1999, 2009, 2018, 2021],
                     labels=["1965-79", "1980-89", "1990-99", "2000-09", "2010-18", "2019-21"])
nm = m.groupby("period", observed=True)["month"].nunique()
pm = lambda s: (s.groupby(m["period"], observed=True).sum() / nm).round(0).astype(int)  # noqa: E731
pf = p & m["active"]
print(pd.DataFrame({
    "datashare": pm(d),
    "panel now": pm(p),
    "panel_only now": pm(p & ~d),
    "panel filtered": pm(pf),
    "panel_only filtered": pm(pf & ~d),
    "ds_only now": pm(d & ~p),
    "ds_only filtered": pm(d & ~pf),
}).T.to_string())
