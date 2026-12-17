"""Test candidate rule differences for cfp / cfp_ia / pchcapx_ia / grcapx against datashare.

Variants are rebuilt from the cached funda + CCM (nothing in the pipeline is modified).
"""
import numpy as np
import pandas as pd

BASE = r"Stock_Characters\dl_blt_Characters\outputs\cache"
FUNDA = BASE + r"\annual_funda.parquet"
CCM = BASE + r"\annual_ccm_links.parquet"
DS = r"Stock_Characters\Supplementary_assistive_files\datashare.csv"


def sdiv(a, b):
    return a / b.replace(0, np.nan)


cols = ["gvkey", "datadate", "fyear", "sic", "ib", "oancf", "act", "che", "lct", "dlc", "txp", "dp",
        "capx", "ppent", "csho", "prcc_f"]
comp = pd.read_parquet(FUNDA, columns=cols)
comp["datadate"] = pd.to_datetime(comp["datadate"])
comp = (comp.sort_values(["gvkey", "datadate"]).drop_duplicates(["gvkey", "datadate"], keep="last")
        .sort_values(["gvkey", "datadate"]).reset_index(drop=True))
for c in cols[4:]:
    comp[c] = pd.to_numeric(comp[c], errors="coerce").astype("float64")

sic_num = pd.to_numeric(comp["sic"], errors="coerce")
s = sic_num.astype("Int64").astype(str)
comp["sic2_panel"] = s.str[:2].where(sic_num.notna())             # 100 -> "10"  (current panel)
comp["sic2_sas"] = s.str.zfill(4).str[:2].where(sic_num.notna())   # 0100 -> "01" (SAS substr)
print("firm-years whose sic2 differs (leading-zero SIC):", int((comp["sic2_panel"] != comp["sic2_sas"]).sum()),
      "of", len(comp))

g = comp.groupby("gvkey")
count = g.cumcount() + 1
mve = comp["prcc_f"] * comp["csho"]


def wca(lag):
    return ((comp["act"] - lag("act") - (comp["che"] - lag("che")))
            - ((comp["lct"] - lag("lct")) - (comp["dlc"] - lag("dlc")) - (comp["txp"] - lag("txp")) - comp["dp"]))


firm_lag = lambda c: g[c].shift(1)
row_lag = lambda c: comp[c].shift(1)          # SAS lag(): previous row, even if it is another firm

has_cf = comp["oancf"].notna()
comp["cfp_panel"] = sdiv(comp["ib"] - wca(firm_lag), mve)
comp.loc[has_cf, "cfp_panel"] = sdiv(comp["oancf"], mve)
comp["cfp_sas"] = sdiv(comp["ib"] - wca(row_lag), mve)   # not nulled at count=1 (cfp is not in req array)
comp.loc[has_cf, "cfp_sas"] = sdiv(comp["oancf"], mve)

# ---- capx ----
raw = comp["capx"]
mask = raw.isna() & (count >= 2)
imp_firm = raw.copy()
imp_firm[mask] = comp.loc[mask, "ppent"] - g["ppent"].shift(1)[mask]
# SAS: lag(ppent) sits inside the IF, so its queue only advances on rows where the IF is true
imp_sas = raw.copy()
imp_sas[mask] = comp.loc[mask, "ppent"] - comp.loc[mask, "ppent"].shift(1)
comp["_imp_firm"], comp["_imp_sas"] = imp_firm, imp_sas

lag_raw = g["capx"].shift(1)
lag_imp_firm = comp.groupby("gvkey")["_imp_firm"].shift(1)
lag_imp_sas = comp["_imp_sas"].shift(1)
comp["pch_P0"] = sdiv(imp_firm - lag_raw.where(lag_raw > 0), lag_raw.where(lag_raw > 0))          # panel today
comp["pch_P1"] = sdiv(imp_firm - lag_imp_firm, lag_imp_firm)                                    # lag after imputation
comp["pch_P2"] = sdiv(imp_sas - lag_imp_sas, lag_imp_sas)                                       # + SAS conditional lag
comp["pch_P3"] = sdiv(imp_firm - lag_imp_firm.where(lag_imp_firm > 0), lag_imp_firm.where(lag_imp_firm > 0))
for c in ["pch_P0", "pch_P1", "pch_P2", "pch_P3"]:
    comp.loc[count == 1, c] = np.nan

lag2_raw = g["capx"].shift(2)
lag2_imp_firm = comp.groupby("gvkey")["_imp_firm"].shift(2)
lag2_imp_sas = comp["_imp_sas"].shift(2)
comp["gr_G0"] = sdiv(imp_firm - lag2_raw, lag2_raw)                 # panel today
comp["gr_G1"] = sdiv(imp_firm - lag2_imp_firm, lag2_imp_firm)
comp["gr_G2"] = sdiv(imp_sas - lag2_imp_sas, lag2_imp_sas)
for c in ["gr_G0", "gr_G1", "gr_G2"]:
    comp.loc[count < 3, c] = np.nan

# ---- pre-CCM industry means (SAS: over all of Compustat) ----
def ia(df, val, sic2):
    return df[val] - df.groupby([sic2, "fyear"], dropna=False)[val].transform("mean")

comp["cfp_ia_V1"] = ia(comp, "cfp_panel", "sic2_panel")   # only change: pre-CCM mean
comp["cfp_ia_V2"] = ia(comp, "cfp_sas", "sic2_panel")     # + SAS first-year cfp
comp["cfp_ia_V3"] = ia(comp, "cfp_sas", "sic2_sas")       # + SAS sic2
comp["pch_ia_W1"] = ia(comp, "pch_P0", "sic2_panel")
comp["pch_ia_W2"] = ia(comp, "pch_P1", "sic2_sas")
comp["pch_ia_W3"] = ia(comp, "pch_P2", "sic2_sas")

# ---- CCM link exactly as build_annual.py ----
ccm = pd.read_parquet(CCM)
ccm["linkdt"] = pd.to_datetime(ccm["linkdt"])
ccm["linkenddt"] = pd.to_datetime(ccm["linkenddt"])
linked = comp.merge(ccm[["gvkey", "permno", "linkdt", "linkenddt"]], on="gvkey", how="inner")
ok = ((linked["linkdt"].isna() | (linked["linkdt"] <= linked["datadate"]))
      & (linked["linkenddt"].isna() | (linked["datadate"] <= linked["linkenddt"])) & linked["permno"].notna())
linked = linked[ok].copy()
linked["permno"] = pd.to_numeric(linked["permno"], errors="coerce").astype("int64")

# post-CCM means (panel today)
linked["cfp_ia_V0"] = ia(linked, "cfp_panel", "sic2_panel")
linked["cfp_ia_V4"] = ia(linked, "cfp_sas", "sic2_sas")    # SAS cfp + SAS sic2 but still post-CCM mean
linked["pch_ia_W0"] = ia(linked, "pch_P0", "sic2_panel")
linked.loc[linked.groupby("gvkey").cumcount() == 0, "pch_ia_W0"] = np.nan   # panel's post-CCM first-row null

# round 2: mean over CCM-linked firms, one fix at a time
linked["cfp_ia_X1"] = ia(linked, "cfp_panel", "sic2_sas")
linked["cfp_ia_X2"] = ia(linked, "cfp_sas", "sic2_panel")
linked["pch_ia_Y0"] = ia(linked, "pch_P0", "sic2_panel")
linked["pch_ia_Y1"] = ia(linked, "pch_P1", "sic2_panel")
linked["pch_ia_Y2"] = ia(linked, "pch_P2", "sic2_panel")
linked["pch_ia_Y3"] = ia(linked, "pch_P2", "sic2_sas")
linked["pch_ia_Y4"] = ia(linked, "pch_P3", "sic2_sas")

# is the row that SAS lag() would borrow from (previous firm's last row) the same in any vintage?
last_dd = comp.groupby("gvkey")["datadate"].transform("max")
comp["prev_firm_dead"] = (last_dd.shift(1) < pd.Timestamp("2019-01-01")).astype("float64")
linked = linked.merge(comp[["gvkey", "datadate", "prev_firm_dead"]], on=["gvkey", "datadate"], how="left")

VARS = ["cfp_panel", "cfp_sas", "cfp_ia_V0", "cfp_ia_V1", "cfp_ia_V2", "cfp_ia_V3", "cfp_ia_V4",
        "cfp_ia_X1", "cfp_ia_X2", "pch_ia_Y0", "pch_ia_Y1", "pch_ia_Y2", "pch_ia_Y3", "pch_ia_Y4",
        "prev_firm_dead",
        "pch_ia_W0", "pch_ia_W1", "pch_ia_W2", "pch_ia_W3", "gr_G0", "gr_G1", "gr_G2"]
ann = linked[["permno", "datadate"] + VARS]
base = ann["datadate"].dt.year * 12 + ann["datadate"].dt.month - 1
parts = []
for lag in range(7, 20):
    p = ann.copy()
    mi = base + lag
    p["month"] = (mi // 12) * 100 + (mi % 12 + 1)
    parts.append(p)
mon = pd.concat(parts, ignore_index=True)
mon = mon.sort_values(["permno", "month", "datadate"]).drop_duplicates(["permno", "month"], keep="last")
mon = mon.drop(columns=["datadate"])

ds = pd.read_csv(DS, usecols=["permno", "DATE", "cfp", "cfp_ia", "pchcapx_ia", "grcapx"])
ds["month"] = (pd.to_numeric(ds["DATE"], errors="coerce") // 100).astype("int64")
ds["permno"] = ds["permno"].astype("int64")
ds = ds.drop(columns=["DATE"]).rename(columns={c: "ds_" + c for c in ["cfp", "cfp_ia", "pchcapx_ia", "grcapx"]})

m = ds.merge(mon, on=["permno", "month"], how="outer")
m = m[(m["month"] >= 196501) & (m["month"] <= 202012)]
n_months = m["month"].nunique()


def score(ds_col, v):
    d, p = m[ds_col], m[v]
    both = d.notna() & p.notna()
    sub = m.loc[both, ["month", ds_col, v]]
    rhos = [x[ds_col].corr(x[v], method="spearman") for _, x in sub.groupby("month") if len(x) >= 50]
    exact = float((np.abs(sub[ds_col] - sub[v]) <= 1e-4).mean())
    return dict(variant=v, med_rho=np.nanmedian(rhos), mean_rho=np.nanmean(rhos), exact=exact,
                ds_only_per_month=(d.notna() & p.isna()).sum() / n_months,
                pan_only_per_month=(d.isna() & p.notna()).sum() / n_months)


LABELS = {
    "cfp_panel": "cfp as panel builds it today",
    "cfp_sas": "cfp with SAS lag() and no first-year null",
    "cfp_ia_V0": "today: panel cfp, mean over CCM-linked firms",
    "cfp_ia_V1": "panel cfp, mean over ALL Compustat",
    "cfp_ia_V2": "SAS cfp, mean over ALL Compustat",
    "cfp_ia_V3": "SAS cfp, ALL Compustat, SAS sic2",
    "cfp_ia_V4": "SAS cfp, SAS sic2, mean over CCM-linked only",
    "pch_ia_W0": "today: raw lag>0, linked mean, first-linked-row null",
    "pch_ia_W1": "today's pchcapx, mean over ALL Compustat",
    "pch_ia_W2": "lag after imputation, ALL Compustat, SAS sic2",
    "pch_ia_W3": "same + SAS conditional lag(ppent)",
    "gr_G0": "grcapx as panel builds it today",
    "gr_G1": "grcapx, lag2 after imputation",
    "gr_G2": "same + SAS conditional lag(ppent)",
    "cfp_ia_X1": "linked mean: only SAS sic2",
    "cfp_ia_X2": "linked mean: only SAS first-year cfp",
    "pch_ia_Y0": "linked mean: only drop first-linked-row null",
    "pch_ia_Y1": "linked mean: lag after imputation, no >0 filter",
    "pch_ia_Y2": "linked mean: + SAS conditional lag(ppent)",
    "pch_ia_Y3": "linked mean: + SAS sic2",
    "pch_ia_Y4": "linked mean: lag after imputation, keep >0, SAS sic2",
}
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 60)
for ds_col, vs in [("ds_cfp", ["cfp_panel", "cfp_sas"]),
                   ("ds_cfp_ia", ["cfp_ia_V0", "cfp_ia_X1", "cfp_ia_X2", "cfp_ia_V4", "cfp_ia_V1"]),
                   ("ds_pchcapx_ia", ["pch_ia_W0", "pch_ia_Y0", "pch_ia_Y1", "pch_ia_Y2", "pch_ia_Y3", "pch_ia_Y4"]),
                   ("ds_grcapx", ["gr_G0", "gr_G1", "gr_G2"])]:
    res = pd.DataFrame([score(ds_col, v) for v in vs])
    res.insert(1, "what", res["variant"].map(LABELS))
    print(f"\n=== datashare {ds_col[3:]} ===")
    print(res.round(4).to_string(index=False))

# ---- direct check of the first-year cfp hypothesis ----
fy = m[m["ds_cfp"].notna() & m["cfp_panel"].isna() & (m["month"] <= 198812)]
print(f"\ncfp: datashare-only firm-months through 1988: {len(fy):,}")
print(f"  of which the SAS-lag variant produces a value: {fy['cfp_sas'].notna().sum():,}")
hit = fy[fy["cfp_sas"].notna()]
print(f"  of those, value equals datashare within 1e-4: {(np.abs(hit['ds_cfp'] - hit['cfp_sas']) <= 1e-4).mean():.3f}")
for flag, name in [(1.0, "previous firm delisted before 2019 (same last row in any vintage)"), (0.0, "previous firm still reporting")]:
    h = hit[hit["prev_firm_dead"] == flag]
    print(f"    {name}: n={len(h):,}, exact={(np.abs(h['ds_cfp'] - h['cfp_sas']) <= 1e-4).mean():.3f}")

# ---- ds_only by period for the capx family ----
m["period"] = pd.cut(m["month"] // 100, [1964, 1995, 2006, 2020], labels=["1965-95", "1996-2006", "2007-20"])
for ds_col, vs in [("ds_pchcapx_ia", ["pch_ia_W0", "pch_ia_W2", "pch_ia_W3"]), ("ds_grcapx", ["gr_G0", "gr_G1", "gr_G2"])]:
    out = {}
    for v in vs:
        only = m[ds_col].notna() & m[v].isna()
        out[v] = only.groupby(m["period"], observed=True).sum() / m.groupby("period", observed=True)["month"].nunique()
    print(f"\n{ds_col[3:]}: datashare-only firm-months per month, by period")
    print(pd.DataFrame(out).round(0).to_string())
