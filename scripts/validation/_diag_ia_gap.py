"""Availability of cfp_ia / pchcapx_ia: datashare vs existing panel column vs rebuilt _60_hxz column."""
import pandas as pd

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"
PARQ = r"Stock_Characters\dl_blt_Characters\outputs\characters\ia_60_hxz.parquet"

ds = pd.read_csv(DS, usecols=["permno", "DATE", "cfp_ia", "pchcapx_ia"])
ds["month"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("int64")
ds["permno"] = ds["permno"].astype("int64")
ds = ds.drop(columns=["DATE"]).rename(columns={"cfp_ia": "ds_cfp_ia", "pchcapx_ia": "ds_pchcapx_ia"})

cols = ["cfp_ia", "cfp_ia_60_hxz", "pchcapx_ia", "pchcapx_ia_60_hxz"]
pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm"] + cols, low_memory=False)
pan = pan.dropna(subset=["permno", "signal_yyyymm"])
pan["permno"] = pan["permno"].astype("int64")
pan["month"] = pan["signal_yyyymm"].astype("int64")
pan = pan.drop(columns=["signal_yyyymm"]).drop_duplicates(["permno", "month"], keep="last")

parq = pd.read_parquet(PARQ)
print("Rows carried from the parquet into the panel (non-null counts):")
for c in ["cfp_ia_60_hxz", "pchcapx_ia_60_hxz"]:
    print(f"  {c}: parquet={parq[c].notna().sum():,}  panel={pan[c].notna().sum():,}")

m = ds.merge(pan, on=["permno", "month"], how="outer")
m = m[(m["month"] >= 196501) & (m["month"] <= 202012)]
m["period"] = pd.cut(m["month"] // 100, [1964, 1979, 1988, 1995, 2006, 2020],
                     labels=["1965-79", "1980-88", "1989-95", "1996-2006", "2007-20"])
n_months = m.groupby("period", observed=True)["month"].nunique()

pd.set_option("display.width", 200)
for base in ["cfp_ia", "pchcapx_ia"]:
    d = m["ds_" + base].notna()
    out = {"datashare": d.groupby(m["period"], observed=True).sum() / n_months}
    for c in [base, base + "_60_hxz"]:
        p = m[c].notna()
        out[c + " | total"] = p.groupby(m["period"], observed=True).sum() / n_months
        out[c + " | ds_only"] = (d & ~p).groupby(m["period"], observed=True).sum() / n_months
        out[c + " | panel_only"] = (~d & p).groupby(m["period"], observed=True).sum() / n_months
    print(f"\n=== {base}: average firms per month ===")
    print(pd.DataFrame(out).round(0).astype(int).T.to_string())
