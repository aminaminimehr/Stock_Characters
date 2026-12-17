import pandas as pd
import numpy as np

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"
FUNDA = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_funda.parquet"
CCM = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_ccm_links.parquet"

ds = pd.read_csv(DS, usecols=["permno", "DATE", "bm"])
ds["yyyymm"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("Int64")
ds["permno"] = pd.to_numeric(ds["permno"], errors="coerce").astype("Int64")
pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm", "bm_60_hxz"])
pan["permno"] = pd.to_numeric(pan["permno"], errors="coerce").astype("Int64")

funda = pd.read_parquet(FUNDA, columns=["gvkey", "datadate", "fyear", "seq", "ceq", "at", "lt", "pstk", "pstkl", "pstkrv", "txditc"])
funda["datadate"] = pd.to_datetime(funda["datadate"])
funda["fye_mon"] = funda["datadate"].dt.month
ccm = pd.read_parquet(CCM)
ccm["permno"] = pd.to_numeric(ccm["permno"], errors="coerce").astype("Int64")
ccm["permco"] = pd.to_numeric(ccm["permco"], errors="coerce").astype("Int64")

# book equity (same formula)
pref = funda["pstkrv"].fillna(funda["pstkl"]).fillna(funda["pstk"]).fillna(0)
se = funda["seq"].copy()
se = se.fillna(funda["ceq"] + pref)
se = se.fillna(funda["at"] - funda["lt"])
funda["be"] = (se + funda["txditc"].fillna(0) - pref) * 1000

# permno -> gvkey (via CCM); for datashare-only firms, find their gvkey and FYE month
for ym in [201501, 202101]:
    ds_p = set(ds.dropna(subset=["bm"]).loc[ds["yyyymm"] == ym, "permno"].dropna().astype(int).unique())
    pan_p = set(pan.dropna(subset=["bm_60_hxz"]).loc[pan["signal_yyyymm"] == ym, "permno"].dropna().astype(int).unique())
    do = np.array(sorted(ds_p - pan_p), dtype="int64")  # datashare-only
    po = np.array(sorted(pan_p - ds_p), dtype="int64")  # panel-only
    print(f"\n=== {ym} ===  datashare_only={len(do)}  panel_only={len(po)}")

    # map permno -> gvkey (most recent CCM link)
    ccm_map = ccm.dropna(subset=["permno"]).sort_values("linkdt").drop_duplicates("permno", keep="last")[["permno", "gvkey"]]
    do_df = pd.DataFrame({"permno": do}).merge(ccm_map, on="permno", how="left")
    po_df = pd.DataFrame({"permno": po}).merge(ccm_map, on="permno", how="left")

    # FYE month distribution of datashare-only (if we can find their gvkey+fyear)
    # June convention: FY y -> June y+1 .. May y+2. So signal yyyymm maps to:
    #   FY = year-1 if month>=6 else year-2
    yr, mon = ym // 100, ym % 100
    fy = yr - 1 if mon >= 6 else yr - 2
    do_be = do_df.merge(funda[funda["fyear"] == fy][["gvkey", "fye_mon", "be"]], on="gvkey", how="left")
    print(f"  [FY={fy}] datashare_only: found Compustat match={do_be['fye_mon'].notna().sum()}/{len(do_be)}")
    print(f"  [FY={fy}] datashare_only FYE month dist:\n{do_be['fye_mon'].value_counts(dropna=False).sort_index().to_string()}")
    print(f"  [FY={fy}] datashare_only with be>0: {(do_be['be']>0).sum()}, be<=0 or NA: {((do_be['be']<=0)|(do_be['be'].isna())).sum()}")

    po_be = po_df.merge(funda[funda["fyear"] == fy][["gvkey", "fye_mon", "be"]], on="gvkey", how="left")
    print(f"  [FY={fy}] panel_only: found Compustat match={po_be['fye_mon'].notna().sum()}/{len(po_be)}")
    print(f"  [FY={fy}] panel_only FYE month dist:\n{po_be['fye_mon'].value_counts(dropna=False).sort_index().to_string()}")
    print(f"  [FY={fy}] panel_only with be>0: {(po_be['be']>0).sum()}, be<=0 or NA: {((po_be['be']<=0)|(po_be['be'].isna())).sum()}")
