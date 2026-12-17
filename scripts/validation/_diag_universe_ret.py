import pandas as pd
import numpy as np

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"
EXC = r"Stock_Characters\dl_blt_Characters\outputs\cache\excess_msf.parquet"

ds = pd.read_csv(DS, usecols=["permno", "DATE", "bm"])
ds["yyyymm"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("Int64")
ds["permno"] = pd.to_numeric(ds["permno"], errors="coerce").astype("Int64")
ds_cnt = ds.dropna(subset=["bm"]).groupby("yyyymm")["permno"].nunique().rename("ds_bm")

pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm", "bm_60_hxz"])
pan["permno"] = pd.to_numeric(pan["permno"], errors="coerce").astype("Int64")
# current panel bm_60 count (active universe = exchcd 1-3, prc>0)
pan_cnt = pan.dropna(subset=["bm_60_hxz"]).groupby("signal_yyyymm")["permno"].nunique().rename("panel_60")

# Candidate active universes from excess_msf
exc = pd.read_parquet(EXC, columns=["permno", "date", "ret", "exchcd", "shrcd"])
exc["permno"] = pd.to_numeric(exc["permno"], errors="coerce").astype("Int64")
exc["exchcd"] = pd.to_numeric(exc["exchcd"], errors="coerce").astype("Int64")
exc["shrcd"] = pd.to_numeric(exc["shrcd"], errors="coerce").astype("Int64")
exc["yyyymm"] = pd.to_datetime(exc["date"]).dt.year * 100 + pd.to_datetime(exc["date"]).dt.month

# bm panel = Compustat be>0 ∩ shrcd-free Dec ME ∩ active universe.
# We can't easily rebuild the full bm panel here, but we CAN approximate the count as:
# min(panel_60, universe count) intersected. Simpler: just count firms in each candidate universe
# that are ALSO in the panel (i.e. apply the candidate universe as a filter to the existing panel).
pan_bm = pan.dropna(subset=["bm_60_hxz"])[["permno", "signal_yyyymm"]].drop_duplicates().rename(columns={"signal_yyyymm": "yyyymm"})

def universe_count(mask, name):
    u = exc[mask].groupby("yyyymm")["permno"].nunique().rename(name)
    # intersect with panel bm rows
    j = pan_bm.merge(exc[mask][["permno", "yyyymm"]].drop_duplicates(), on=["permno", "yyyymm"], how="inner")
    c = j.groupby("yyyymm")["permno"].nunique().rename(name)
    return c

u_e_ret = universe_count((exc["exchcd"].isin([1,2,3])) & (exc["ret"].notna()), "u_e13_ret")
u_es_ret = universe_count((exc["exchcd"].isin([1,2,3])) & (exc["shrcd"].isin([10,11])) & (exc["ret"].notna()), "u_e13_s1011_ret")
u_es_any = universe_count((exc["exchcd"].isin([1,2,3])) & (exc["shrcd"].isin([10,11])), "u_e13_s1011_any")

df = pd.concat([ds_cnt, pan_cnt, u_e_ret, u_es_ret, u_es_any], axis=1)
df = df[df.index >= 199501]
print("Spot months (datashare vs panel vs candidate active-universe filters applied to panel):")
for ym in [199501, 200501, 201501, 202001, 202101, 202106, 202112]:
    if ym in df.index:
        r = df.loc[ym]
        print(f"  {ym}: ds_bm={int(r['ds_bm'])} panel_60={int(r['panel_60'])} | e13+ret={int(r.get('u_e13_ret',0))} e13+s1011+ret={int(r.get('u_es_ret',0))} e13+s1011+any={int(r.get('u_es_any',0))}")
print()
print("Mean gap (ds - candidate):")
for c in ["u_e13_ret", "u_es_ret", "u_es_any", "panel_60"]:
    print(f"  {c}: {(df['ds_bm']-df[c]).mean():.1f}")