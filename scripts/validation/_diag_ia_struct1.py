"""Where does datashare have a value that the panel lacks, by year and by character?"""
import pandas as pd
import pyarrow.parquet as pq

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"
FUNDA = r"Stock_Characters\dl_blt_Characters\outputs\cache\annual_funda.parquet"

print("funda columns:", pq.read_schema(FUNDA).names)

CHARS = ["cfp", "cfp_ia", "acc", "absacc", "pchcapx_ia", "chpmia", "chempia", "grcapx", "agr", "ep"]
ds_head = pd.read_csv(DS, nrows=0).columns.tolist()
pan_head = pd.read_csv(PAN, nrows=0).columns.tolist()
chars = [c for c in CHARS if c in ds_head and c in pan_head]
print("chars compared:", chars)

ds = pd.read_csv(DS, usecols=["permno", "DATE"] + chars)
ds["month"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("int64")
ds["permno"] = ds["permno"].astype("int64")
ds = ds[ds["month"] % 100 == 12]

pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm"] + chars, low_memory=False)
pan = pan.dropna(subset=["permno", "signal_yyyymm"])
pan["permno"] = pan["permno"].astype("int64")
pan["month"] = pan["signal_yyyymm"].astype("int64")
pan = pan[pan["month"] % 100 == 12].drop(columns=["signal_yyyymm"])
pan = pan.drop_duplicates(["permno", "month"], keep="last")

m = ds.merge(pan, on=["permno", "month"], how="left", suffixes=("_ds", "_pan"), indicator=True)
m["year"] = m["month"] // 100
m = m[(m["year"] >= 1965) & (m["year"] <= 2020)]

pd.set_option("display.width", 250)
for c in chars:
    has_ds = m[f"{c}_ds"].notna()
    ds_only = has_ds & m[f"{c}_pan"].isna()
    no_row = ds_only & (m["_merge"] == "left_only")
    g = pd.DataFrame({"year": m["year"], "ds": has_ds, "ds_only": ds_only, "no_panel_row": no_row}).groupby("year").sum()
    print(f"\n=== {c}: December of each year (ds count, ds_only, of which panel has no row at all) ===")
    print(g.iloc[::3].T.to_string())
