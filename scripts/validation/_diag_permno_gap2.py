import pandas as pd
import numpy as np

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"
CRSP = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_60_hxz_crsp_msf_me.parquet"
DECM = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_60_hxz_crsp_dec_me_noshrcd.parquet"
CCM = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_ccm_links.parquet"
FUNDA = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_funda.parquet"

ds = pd.read_csv(DS, usecols=["permno", "DATE", "bm"])
ds["yyyymm"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("Int64")
ds["permno"] = pd.to_numeric(ds["permno"], errors="coerce").astype("Int64")

pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm", "bm_60_hxz"])
pan["permno"] = pd.to_numeric(pan["permno"], errors="coerce").astype("Int64")

crsp = pd.read_parquet(CRSP, columns=["permno", "shrcd", "exchcd", "monthend"])
crsp["permno"] = pd.to_numeric(crsp["permno"], errors="coerce").astype("Int64")

for ym in [201501, 202101]:
    ds_p = set(ds.dropna(subset=["bm"]).loc[ds["yyyymm"] == ym, "permno"].dropna().astype(int).unique())
    pan_p = set(pan.dropna(subset=["bm_60_hxz"]).loc[pan["signal_yyyymm"] == ym, "permno"].dropna().astype(int).unique())
    po = np.array(sorted(pan_p - ds_p), dtype="int64")  # panel-only
    do = np.array(sorted(ds_p - pan_p), dtype="int64")  # datashare-only
    print(f"\n=== {ym} ===")
    print(f"  panel_only={len(po)}  datashare_only={len(do)}")
    # shrcd/exchcd of panel-only permnos (from the shrcd-10/11 cache; if missing, they're non-10/11)
    crsp_info = crsp.dropna(subset=["permno"]).drop_duplicates("permno").set_index("permno")
    def shrcd_exch(arr):
        s = pd.Index(arr, name="permno")
        m = crsp_info.reindex(s)
        return m
    if len(po):
        mpi = shrcd_exch(po)
        print(f"  panel_only in shrcd-10/11 cache: {mpi['shrcd'].notna().sum()} / {len(po)}")
        print(f"  panel_only exchcd dist:\n{mpi['exchcd'].value_counts(dropna=False).to_string()}")
    if len(do):
        doi = shrcd_exch(do)
        print(f"  datashare_only in shrcd-10/11 cache: {doi['shrcd'].notna().sum()} / {len(do)}")
        print(f"  datashare_only exchcd dist:\n{doi['exchcd'].value_counts(dropna=False).to_string()}")

# For 202101 datashare_only: do they have a Compustat book equity and a December ME?
print("\n=== 202101 datashare-only: Compustat/DecME presence ===")
ds_p = set(ds.dropna(subset=["bm"]).loc[ds["yyyymm"] == 202101, "permno"].dropna().astype(int).unique())
pan_p = set(pan.dropna(subset=["bm_60_hxz"]).loc[pan["signal_yyyymm"] == 202101, "permno"].dropna().astype(int).unique())
do = np.array(sorted(ds_p - pan_p), dtype="int64")
ccm = pd.read_parquet(CCM)
ccm["permno"] = pd.to_numeric(ccm["permno"], errors="coerce").astype("Int64")
ccm_permnos = set(ccm["permno"].dropna().astype(int).unique())
print(f"  datashare_only={len(do)}; of these in CCM(linkprim P/C,L): {len(set(do)&ccm_permnos)}")
dec = pd.read_parquet(DECM)
dec["permco"] = pd.to_numeric(dec["permco"], errors="coerce").astype("Int64")
# need permno->permco; use ccm
ccm_pc = ccm.dropna(subset=["permno","permco"])[["permno","permco"]].drop_duplicates()
do_df = pd.DataFrame({"permno": do})
do_df = do_df.merge(ccm_pc, on="permno", how="left")
print(f"  datashare_only with a permco in CCM: {do_df['permco'].notna().sum()}")
