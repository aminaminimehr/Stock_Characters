import pandas as pd
import numpy as np

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"

ds = pd.read_csv(DS, usecols=["permno", "DATE", "bm"])
ds["yyyymm"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("Int64")
ds["permno"] = pd.to_numeric(ds["permno"], errors="coerce").astype("Int64")

pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm", "bm_60_hxz"])
pan["permno"] = pd.to_numeric(pan["permno"], errors="coerce").astype("Int64")

# July step test: month-to-month change in count, averaged over all years
ds_cnt = ds.dropna(subset=["bm"]).groupby("yyyymm")["permno"].nunique()
pan_cnt = pan.dropna(subset=["bm_60_hxz"]).groupby("signal_yyyymm")["permno"].nunique()

# Average delta by calendar month (over all years 1965-2021)
def avg_month_delta(s):
    s = s.dropna()
    d = pd.DataFrame({"yyyymm": s.index.astype(int), "n": s.values})
    d["year"] = d["yyyymm"] // 100
    d["mon"] = d["yyyymm"] % 100
    d = d.sort_values("yyyymm")
    d["delta"] = d["n"].diff()
    d = d[(d["mon"] != 1) & (d["year"] >= 1966) & (d["year"] <= 2021)]
    return d.groupby("mon")["delta"].mean()

print("Avg month-to-month change in count, by calendar month:")
ds_d = avg_month_delta(ds_cnt)
pan_d = avg_month_delta(pan_cnt)
cmp = pd.DataFrame({"datashare": ds_d, "panel_60": pan_d})
print(cmp.round(1).to_string())
print()
print("July step (mon=7 delta):  datashare=%.1f  panel_60=%.1f" % (ds_d.get(7, np.nan), pan_d.get(7, np.nan)))
print("June->July is the HXZ refresh month; panel should show a spike at mon=7 if using June convention.")

# Set comparison for a recent month and a mid-sample month
for ym in [201501, 202101]:
    ds_p = set(ds.dropna(subset=["bm"]).loc[ds["yyyymm"] == ym, "permno"].dropna().astype(int).unique())
    pan_p = set(pan.dropna(subset=["bm_60_hxz"]).loc[pan["signal_yyyymm"] == ym, "permno"].dropna().astype(int).unique())
    print(f"\n{ym}: ds={len(ds_p)} panel={len(pan_p)} ds_only={len(ds_p-pan_p)} panel_only={len(pan_p-ds_p)} both={len(ds_p&pan_p)}")
