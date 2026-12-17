"""Extract the columns needed for the cfp availability diagnostics into small parquet files.

The two CSVs are several GB each, so the diagnostics read these extracts instead.
Written to the system temp directory (nothing in the repo is modified).
"""
import tempfile
from pathlib import Path

import pandas as pd

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
PAN = r"Stock_Characters\dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv"
TMP = Path(tempfile.gettempdir())
DS_OUT = TMP / "_diag_cfp_ds.parquet"
PAN_OUT = TMP / "_diag_cfp_pan.parquet"

CHARS = ["cfp", "cfp_ia", "ep", "sp", "lev", "dy", "cashpr", "age", "agr", "currat", "depr", "acc",
         "absacc", "pctacc", "mve_ia", "bm", "mvel1", "mom1m", "sic2", "roaq", "cash"]

ds_cols = pd.read_csv(DS, nrows=0).columns.tolist()
pan_cols = pd.read_csv(PAN, nrows=0).columns.tolist()

use = [c for c in CHARS if c in ds_cols]
ds = pd.read_csv(DS, usecols=["permno", "DATE"] + use, engine="pyarrow")
ds["month"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("int64")
ds["permno"] = ds["permno"].astype("int64")
ds = ds.drop(columns=["DATE"])
ds.to_parquet(DS_OUT, index=False)
print(f"datashare: {len(ds):,} rows, months {ds['month'].min()}-{ds['month'].max()} -> {DS_OUT}", flush=True)
del ds

use = [c for c in CHARS + ["cfp_ia_60_hxz", "bm_60_hxz", "sic", "excess_return"] if c in pan_cols]
pan = pd.read_csv(PAN, usecols=["permno", "signal_yyyymm"] + use, engine="pyarrow")
pan = pan.dropna(subset=["permno", "signal_yyyymm"])
pan["permno"] = pan["permno"].astype("int64")
pan["month"] = pan["signal_yyyymm"].astype("int64")
pan = pan.drop(columns=["signal_yyyymm"])
n = len(pan)
pan = pan.drop_duplicates(["permno", "month"], keep="last")
print(f"panel: {n:,} rows ({n - len(pan):,} duplicate permno-months dropped), "
      f"months {pan['month'].min()}-{pan['month'].max()} -> {PAN_OUT}", flush=True)
pan.to_parquet(PAN_OUT, index=False)
