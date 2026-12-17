import pandas as pd
import numpy as np

DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"
ds = pd.read_csv(DS, usecols=["permno", "DATE", "bm"])
ds["bm"] = pd.to_numeric(ds["bm"], errors="coerce")
bm = ds["bm"].dropna()
print("datashare bm sign distribution:")
print(f"  total non-null: {len(bm):,}")
print(f"  bm > 0 : {(bm>0).sum():,} ({100*(bm>0).mean():.2f}%)")
print(f"  bm <= 0: {(bm<=0).sum():,} ({100*(bm<=0).mean():.2f}%)")
print(f"  bm == 0: {(bm==0).sum():,}")
print(f"  bm < 0 : {(bm<0).sum():,}")
print(f"  bm min={bm.min():.4f} max={bm.max():.4f} median={bm.median():.4f}")
# bm_ia sign too
ds2 = pd.read_csv(DS, usecols=["permno", "DATE", "bm_ia"])
ds2["bm_ia"] = pd.to_numeric(ds2["bm_ia"], errors="coerce")
bia = ds2["bm_ia"].dropna()
print(f"\ndatashare bm_ia: total non-null={len(bia):,}, <=0: {(bia<=0).sum():,}, min={bia.min():.4f} max={bia.max():.4f}")
