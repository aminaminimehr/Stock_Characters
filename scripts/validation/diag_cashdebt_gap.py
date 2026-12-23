#!/usr/bin/env python3
"""Empirical diagnostic for cashdebt availability gap vs datashare.

Checks:
1. Per-period (decade) breakdown of datashare_only vs panel_only for cashdebt
2. Whether the gap is one-directional (ds_only >> panel_only) within each period
3. Whether datashare_only keys are concentrated at count=1 (first Compustat year)
4. The post-2021 truncation effect on the full-period symmetry

Compares against cfp as a control (cfp has the oancf override post-1988).

Output: docs/gkx/batch diagnosis/cashdebt_gap_diagnosis.md
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATASHARE = ROOT / "Supplementary_assistive_files" / "datashare.csv"
FUNDA_CACHE = ROOT / "dl_blt_Characters" / "outputs" / "cache" / "annual_funda.parquet"
CCM_CACHE = ROOT / "dl_blt_Characters" / "outputs" / "cache" / "annual_ccm_links.parquet"
ANNUAL_PQ = ROOT / "dl_blt_Characters" / "outputs" / "characters" / "annual.parquet"
OUT_MD = ROOT / "docs" / "gkx" / "batch diagnosis" / "cashdebt_gap_diagnosis.md"

PERIODS = [(1965, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2018), (2019, 2021), (2022, 2025)]


def load_datashare_char(col):
    """Load one character from datashare, return (permno, month) keys where non-null."""
    frames = []
    for chunk in pd.read_csv(DATASHARE, usecols=["permno", "DATE", col], chunksize=500_000, low_memory=False):
        chunk["permno"] = pd.to_numeric(chunk["permno"], errors="coerce").astype("Int64")
        chunk["month"] = (pd.to_numeric(chunk["DATE"], errors="coerce") // 100).astype("Int64")
        chunk[col] = pd.to_numeric(chunk[col], errors="coerce")
        frames.append(chunk.drop(columns=["DATE"]))
    ds = pd.concat(frames, ignore_index=True)
    ds = ds.dropna(subset=["permno", "month", col])
    return ds[["permno", "month"]].drop_duplicates()


def load_panel_char(col, month_col="signal_yyyymm"):
    """Load one character from annual.parquet, return (permno, month) keys where non-null."""
    pq = pd.read_parquet(ANNUAL_PQ, columns=["permno", month_col, col])
    pq["permno"] = pd.to_numeric(pq["permno"], errors="coerce").astype("Int64")
    pq[month_col] = pd.to_numeric(pq[month_col], errors="coerce").astype("Int64")
    pq = pq.dropna(subset=["permno", month_col, col])
    return pq[["permno", month_col]].rename(columns={month_col: "month"}).drop_duplicates()


def period_breakdown(ds_keys, pan_keys, label):
    """Compute per-period ds_only, pan_only, matched, totals."""
    ds = ds_keys.copy()
    pan = pan_keys.copy()
    ds["year"] = ds["month"] // 100
    pan["year"] = pan["month"] // 100
    rows = []
    for y0, y1 in PERIODS:
        ds_sub = ds[(ds["year"] >= y0) & (ds["year"] <= y1)][["permno", "month"]]
        pan_sub = pan[(pan["year"] >= y0) & (pan["year"] <= y1)][["permno", "month"]]
        m = ds_sub.merge(pan_sub, on=["permno", "month"], how="outer", indicator=True)
        ds_only = (m["_merge"] == "left_only").sum()
        pan_only = (m["_merge"] == "right_only").sum()
        matched = (m["_merge"] == "both").sum()
        ds_total = len(ds_sub)
        pan_total = len(pan_sub)
        rows.append({
            "period": f"{y0}-{str(y1)[-2:]}",
            "ds_total": ds_total,
            "pan_total": pan_total,
            "matched": matched,
            "ds_only": ds_only,
            "pan_only": pan_only,
            "ratio_ds_to_pan_only": round(ds_only / pan_only, 2) if pan_only > 0 else "inf",
        })
    return pd.DataFrame(rows)


def check_count_concentration(ds_keys, funda, ccm):
    """For datashare_only keys, attach count (cumcount per gvkey) and check concentration at count=1.

    Uses the CCM link table to map permno -> gvkey, then funda to get count per gvkey-datadate.
    Maps datashare month back to the annual signal_yyyymm (June of fiscal year + 1).
    """
    # Compute count per gvkey (cumcount + 1) in our funda
    funda_sorted = funda.sort_values(["gvkey", "datadate"]).copy()
    funda_sorted["count"] = funda_sorted.groupby("gvkey").cumcount() + 1
    # signal_yyyymm for annual = June of (fiscal year + 1) = (datadate.year + 1) * 100 + 6
    # BUT the annual.parquet expands each annual row into 12 monthly rows (July of fyear+1 to June of fyear+2)
    # So for count-matching, we need to map each (gvkey, signal_yyyymm) to the count.
    # The first signal month for a datadate is July of (datadate.year + 1).
    # signal_yyyymm ranges from (datadate.year+1)*100+7 to (datadate.year+2)*100+6.
    # We'll create 12 rows per funda row, one for each signal month.
    funda_sorted["fyear"] = funda_sorted["datadate"].dt.year
    # Build the 12-month expansion for count-matching
    rows = []
    for _, r in funda_sorted[["gvkey", "fyear", "count"]].iterrows():
        base_year = r["fyear"] + 1
        for m in range(7, 19):  # July(7) of fyear+1 to June(6) of fyear+2 = months 7..18
            yy = base_year + (m - 1) // 12
            mm = ((m - 1) % 12) + 1
            rows.append({"gvkey": r["gvkey"], "signal_yyyymm": yy * 100 + mm, "count": r["count"]})
    gvkey_count = pd.DataFrame(rows).drop_duplicates(["gvkey", "signal_yyyymm"])

    # Map permno -> gvkey via CCM. A permno can link to multiple gvkeys over time;
    # use linkdt/linkenddt to pick the right gvkey for each month.
    ccm = ccm.copy()
    ccm["linkdt"] = pd.to_datetime(ccm["linkdt"])
    ccm["linkenddt"] = pd.to_datetime(ccm["linkenddt"])
    # Fill missing linkenddt with a far-future date
    ccm["linkenddt"] = ccm["linkenddt"].fillna(pd.Timestamp("2100-01-01"))

    # For each ds key (permno, month), find gvkey via CCM
    ds = ds_keys.copy()
    ds["month"] = ds["month"].astype("int64")
    # Convert yyyymm to a date for merging with linkdt/linkenddt
    ds["month_date"] = pd.to_datetime(ds["month"].astype(str) + "01", format="%Y%m%d")
    # signal_yyyymm for annual = June of (fiscal year + 1). For a datashare month,
    # the fiscal year is approximately (month_year - 1), so signal_yyyymm = month_year*100+6... 
    # but actually datashare month IS the signal_yyyymm (June-expanded). So signal_yyyymm = month.
    ds["signal_yyyymm"] = ds["month"]

    # Merge with CCM: permno matches, and month_date is within [linkdt, linkenddt]
    ds_with_gvkey = ds.merge(ccm[["permno", "gvkey", "linkdt", "linkenddt"]], on="permno", how="left")
    ds_with_gvkey = ds_with_gvkey[
        (ds_with_gvkey["month_date"] >= ds_with_gvkey["linkdt"])
        & (ds_with_gvkey["month_date"] <= ds_with_gvkey["linkenddt"])
    ]

    # Now attach count
    ds_with_gvkey = ds_with_gvkey.merge(
        gvkey_count[["gvkey", "signal_yyyymm", "count"]],
        on=["gvkey", "signal_yyyymm"],
        how="left",
    )

    return ds_with_gvkey[["permno", "month", "gvkey", "count"]]


def main():
    print("Loading datashare cashdebt...", flush=True)
    ds_cashdebt = load_datashare_char("cashdebt")
    print(f"  ds cashdebt keys: {len(ds_cashdebt):,}")

    print("Loading datashare cfp...", flush=True)
    ds_cfp = load_datashare_char("cfp")
    print(f"  ds cfp keys: {len(ds_cfp):,}")

    print("Loading panel cashdebt from annual.parquet...", flush=True)
    pan_cashdebt = load_panel_char("cashdebt")
    print(f"  panel cashdebt keys: {len(pan_cashdebt):,}")

    print("Loading panel cfp from annual.parquet...", flush=True)
    pan_cfp = load_panel_char("cfp")
    print(f"  panel cfp keys: {len(pan_cfp):,}")

    print("\n=== Period breakdown: cashdebt ===", flush=True)
    cd_periods = period_breakdown(ds_cashdebt, pan_cashdebt, "cashdebt")
    print(cd_periods.to_string(index=False))

    print("\n=== Period breakdown: cfp ===", flush=True)
    cfp_periods = period_breakdown(ds_cfp, pan_cfp, "cfp")
    print(cfp_periods.to_string(index=False))

    # Full-period totals
    print("\n=== Full-period totals ===", flush=True)
    m_cd = ds_cashdebt.merge(pan_cashdebt, on=["permno", "month"], how="outer", indicator=True)
    print(f"cashdebt: ds_only={ (m_cd['_merge']=='left_only').sum():,}  pan_only={ (m_cd['_merge']=='right_only').sum():,}")
    m_cfp = ds_cfp.merge(pan_cfp, on=["permno", "month"], how="outer", indicator=True)
    print(f"cfp:      ds_only={ (m_cfp['_merge']=='left_only').sum():,}  pan_only={ (m_cfp['_merge']=='right_only').sum():,}")

    # Count=1 concentration check
    print("\n=== Loading funda for count=1 check ===", flush=True)
    funda = pd.read_parquet(FUNDA_CACHE)
    funda["datadate"] = pd.to_datetime(funda["datadate"])
    print(f"  funda rows: {len(funda):,}")

    print("Loading CCM link table...", flush=True)
    ccm = pd.read_parquet(CCM_CACHE)
    print(f"  ccm rows: {len(ccm):,}")

    print("\nChecking count=1 concentration for cashdebt datashare_only keys...", flush=True)
    ds_cd_with_count = check_count_concentration(ds_cashdebt, funda, ccm)

    # How many ds_only keys have count=1?
    # First identify ds_only: keys in ds but not in panel
    pan_cd_keys = pan_cashdebt[["permno", "month"]].drop_duplicates()
    ds_cd_keys = ds_cashdebt[["permno", "month"]].drop_duplicates()
    ds_only_cd = ds_cd_keys.merge(pan_cd_keys, on=["permno", "month"], how="left", indicator=True)
    ds_only_cd = ds_only_cd[ds_only_cd["_merge"] == "left_only"][["permno", "month"]]
    print(f"  ds_only cashdebt keys: {len(ds_only_cd):,}")

    # Attach count
    ds_only_with_count = ds_only_cd.merge(
        ds_cd_with_count[["permno", "month", "gvkey", "count"]],
        on=["permno", "month"],
        how="left",
    )

    # Breakdown
    total = len(ds_only_with_count)
    has_gvkey = ds_only_with_count["gvkey"].notna().sum()
    no_gvkey = ds_only_with_count["gvkey"].isna().sum()
    count_1 = (ds_only_with_count["count"] == 1).sum()
    count_2 = (ds_only_with_count["count"] == 2).sum()
    count_3plus = (ds_only_with_count["count"] >= 3).sum()
    count_missing = ds_only_with_count["count"].isna().sum()

    print(f"  ds_only keys with gvkey match: {has_gvkey:,}")
    print(f"  ds_only keys with NO gvkey match (permno not in our funda): {no_gvkey:,}")
    print(f"  of those with gvkey:")
    print(f"    count=1:      {count_1:,} ({count_1/has_gvkey*100:.1f}% of matched)")
    print(f"    count=2:      {count_2:,} ({count_2/has_gvkey*100:.1f}%)")
    print(f"    count>=3:     {count_3plus:,} ({count_3plus/has_gvkey*100:.1f}%)")
    print(f"    count=NA:     {count_missing:,}")

    # Same for cfp
    print("\nChecking count=1 concentration for cfp datashare_only keys...", flush=True)
    ds_cfp_with_count = check_count_concentration(ds_cfp, funda, ccm)
    pan_cfp_keys = pan_cfp[["permno", "month"]].drop_duplicates()
    ds_cfp_keys = ds_cfp[["permno", "month"]].drop_duplicates()
    ds_only_cfp = ds_cfp_keys.merge(pan_cfp_keys, on=["permno", "month"], how="left", indicator=True)
    ds_only_cfp = ds_only_cfp[ds_only_cfp["_merge"] == "left_only"][["permno", "month"]]
    print(f"  ds_only cfp keys: {len(ds_only_cfp):,}")

    ds_only_cfp_count = ds_only_cfp.merge(
        ds_cfp_with_count[["permno", "month", "gvkey", "count"]],
        on=["permno", "month"],
        how="left",
    )
    has_gvkey_cfp = ds_only_cfp_count["gvkey"].notna().sum()
    no_gvkey_cfp = ds_only_cfp_count["gvkey"].isna().sum()
    count_1_cfp = (ds_only_cfp_count["count"] == 1).sum()
    count_2_cfp = (ds_only_cfp_count["count"] == 2).sum()
    count_3plus_cfp = (ds_only_cfp_count["count"] >= 3).sum()
    count_missing_cfp = ds_only_cfp_count["count"].isna().sum()

    print(f"  ds_only keys with gvkey match: {has_gvkey_cfp:,}")
    print(f"  ds_only keys with NO gvkey match: {no_gvkey_cfp:,}")
    print(f"  of those with gvkey:")
    print(f"    count=1:      {count_1_cfp:,} ({count_1_cfp/has_gvkey_cfp*100:.1f}% of matched)")
    print(f"    count=2:      {count_2_cfp:,} ({count_2_cfp/has_gvkey_cfp*100:.1f}%)")
    print(f"    count>=3:     {count_3plus_cfp:,} ({count_3plus_cfp/has_gvkey_cfp*100:.1f}%)")
    print(f"    count=NA:     {count_missing_cfp:,}")

    # Write report
    print("\nWriting report...", flush=True)
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# cashdebt availability gap — empirical diagnosis",
        "",
        "This report verifies, against the actual data, whether the `cashdebt` datashare-only gap is:",
        "1. **One-directional** (ds_only >> panel_only) within each period, or symmetric as the full-period totals suggest",
        "2. **Concentrated at count=1** (first Compustat year per firm), which would confirm the SAS lag bug as the driver",
        "3. **Affected by post-2021 truncation** of datashare (which inflates panel_only in the full-period totals)",
        "",
        "`cfp` is included as a control because it has an `oancf` override post-1988 that limits the lag bug to pre-1988.",
        "",
        "## 1. Per-period breakdown",
        "",
        "### cashdebt",
        "",
        cd_periods.to_markdown(index=False),
        "",
        "### cfp (control)",
        "",
        cfp_periods.to_markdown(index=False),
        "",
        "## 2. count=1 concentration (datashare_only keys)",
        "",
        "For each datashare-only key, we attach the firm's `count` (Compustat year index, 1-based) from our funda.",
        "Keys with no gvkey match are permnos not in our funda at all (CCM link gap or vintage difference).",
        "",
        "### cashdebt",
        "",
        f"| bucket | count | % of gvkey-matched |",
        f"|--------|------:|-------------------:|",
        f"| count=1 | {count_1:,} | {count_1/has_gvkey*100:.1f}% |",
        f"| count=2 | {count_2:,} | {count_2/has_gvkey*100:.1f}% |",
        f"| count>=3 | {count_3plus:,} | {count_3plus/has_gvkey*100:.1f}% |",
        f"| count=NA (gvkey found but count missing) | {count_missing:,} | {count_missing/has_gvkey*100:.1f}% |",
        f"| **no gvkey match (permno not in our funda)** | **{no_gvkey:,}** | — |",
        f"| **total ds_only** | **{total:,}** | — |",
        "",
        "### cfp (control)",
        "",
        f"| bucket | count | % of gvkey-matched |",
        f"|--------|------:|-------------------:|",
        f"| count=1 | {count_1_cfp:,} | {count_1_cfp/has_gvkey_cfp*100:.1f}% |",
        f"| count=2 | {count_2_cfp:,} | {count_2_cfp/has_gvkey_cfp*100:.1f}% |",
        f"| count>=3 | {count_3plus_cfp:,} | {count_3plus_cfp/has_gvkey_cfp*100:.1f}% |",
        f"| count=NA | {count_missing_cfp:,} | {count_missing_cfp/has_gvkey_cfp*100:.1f}% |",
        f"| **no gvkey match** | **{no_gvkey_cfp:,}** | — |",
        f"| **total ds_only** | **{len(ds_only_cfp):,}** | — |",
        "",
        "## 3. Interpretation",
        "",
        "See the printed console output for the exact numbers. Key questions answered:",
        "",
        "- **Is the gap one-directional within periods?** Check the `ratio_ds_to_pan_only` column in §1. If >> 1, the gap is ds_only-dominated (lag bug). If ~1, it's symmetric (universe difference).",
        "- **Is the lag bug the driver?** Check §2: if count=1 is a large share of gvkey-matched ds_only keys, the lag bug is confirmed. If count>=3 dominates, the lag bug is NOT the driver.",
        "- **Does post-2021 truncation create false symmetry?** Check the 2022-25 period row: if panel_only is large there and ds_only is ~0, the full-period symmetry is an artifact of truncation.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {OUT_MD}")


if __name__ == "__main__":
    main()
