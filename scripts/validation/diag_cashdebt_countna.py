#!/usr/bin/env python3
"""Investigate the count=NA bucket in the cashdebt gap decomposition.

The count=NA bucket = datashare-only keys where:
  - permno links to a gvkey via CCM (so the firm IS in our Compustat)
  - but the datashare month does NOT fall in any funda row's 12-month signal expansion
    (July of fyear+1 to June of fyear+2)

This script checks:
1. For each count=NA key, what is the nearest funda datadate for that gvkey?
2. What is the gap between the datashare month and the funda datadate?
3. Does the datashare month fall BEFORE our expansion window (timing lead) or AFTER (timing lag)?
4. Is there a systematic fiscal-year-end misalignment?

Output: docs/gkx/batch diagnosis/cashdebt_countna_investigation.md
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
OUT_MD = ROOT / "docs" / "gkx" / "batch diagnosis" / "cashdebt_countna_investigation.md"


def load_datashare_char(col):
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
    pq = pd.read_parquet(ANNUAL_PQ, columns=["permno", month_col, col])
    pq["permno"] = pd.to_numeric(pq["permno"], errors="coerce").astype("Int64")
    pq[month_col] = pd.to_numeric(pq[month_col], errors="coerce").astype("Int64")
    pq = pq.dropna(subset=["permno", month_col, col])
    return pq[["permno", month_col]].rename(columns={month_col: "month"}).drop_duplicates()


def main():
    print("Loading datashare cashdebt...", flush=True)
    ds_cashdebt = load_datashare_char("cashdebt")
    print(f"  ds cashdebt keys: {len(ds_cashdebt):,}")

    print("Loading panel cashdebt from annual.parquet...", flush=True)
    pan_cashdebt = load_panel_char("cashdebt")
    print(f"  panel cashdebt keys: {len(pan_cashdebt):,}")

    # ds_only
    pan_cd_keys = pan_cashdebt[["permno", "month"]].drop_duplicates()
    ds_cd_keys = ds_cashdebt[["permno", "month"]].drop_duplicates()
    ds_only_cd = ds_cd_keys.merge(pan_cd_keys, on=["permno", "month"], how="left", indicator=True)
    ds_only_cd = ds_only_cd[ds_only_cd["_merge"] == "left_only"][["permno", "month"]]
    print(f"  ds_only cashdebt keys: {len(ds_only_cd):,}")

    # Load funda and CCM
    print("Loading funda...", flush=True)
    funda = pd.read_parquet(FUNDA_CACHE)
    funda["datadate"] = pd.to_datetime(funda["datadate"])
    funda["fyear"] = funda["datadate"].dt.year
    print(f"  funda rows: {len(funda):,}")

    print("Loading CCM...", flush=True)
    ccm = pd.read_parquet(CCM_CACHE)
    ccm["linkdt"] = pd.to_datetime(ccm["linkdt"])
    ccm["linkenddt"] = pd.to_datetime(ccm["linkenddt"])
    ccm["linkenddt"] = ccm["linkenddt"].fillna(pd.Timestamp("2100-01-01"))
    print(f"  ccm rows: {len(ccm):,}")

    # Attach gvkey to ds_only keys via CCM
    ds = ds_only_cd.copy()
    ds["month"] = ds["month"].astype("int64")
    ds["month_date"] = pd.to_datetime(ds["month"].astype(str) + "01", format="%Y%m%d")
    ds_with_gvkey = ds.merge(ccm[["permno", "gvkey", "linkdt", "linkenddt"]], on="permno", how="left")
    ds_with_gvkey = ds_with_gvkey[
        (ds_with_gvkey["month_date"] >= ds_with_gvkey["linkdt"])
        & (ds_with_gvkey["month_date"] <= ds_with_gvkey["linkenddt"])
    ]
    print(f"  ds_only keys with gvkey match: {len(ds_with_gvkey):,}")

    # Build the 12-month expansion per funda row (same as original diagnostic)
    funda_sorted = funda.sort_values(["gvkey", "datadate"]).copy()
    funda_sorted["count"] = funda_sorted.groupby("gvkey").cumcount() + 1
    funda_sorted["fyear"] = funda_sorted["datadate"].dt.year

    # For each gvkey, get all datadates and their counts
    gvkey_datadates = funda_sorted[["gvkey", "datadate", "fyear", "count"]].copy()
    gvkey_datadates["datadate_month"] = gvkey_datadates["datadate"].dt.year * 100 + gvkey_datadates["datadate"].dt.month

    # Build expansion: July(fyear+1) to June(fyear+2)
    rows = []
    for _, r in gvkey_datadates.iterrows():
        base_year = r["fyear"] + 1
        for m in range(7, 19):
            yy = base_year + (m - 1) // 12
            mm = ((m - 1) % 12) + 1
            rows.append({"gvkey": r["gvkey"], "signal_yyyymm": yy * 100 + mm, "count": r["count"], "datadate": r["datadate"], "fyear": r["fyear"]})
    gvkey_count = pd.DataFrame(rows).drop_duplicates(["gvkey", "signal_yyyymm"])

    # Merge to find count
    ds_with_count = ds_with_gvkey.merge(
        gvkey_count[["gvkey", "signal_yyyymm", "count", "datadate", "fyear"]],
        left_on=["gvkey", "month"],
        right_on=["gvkey", "signal_yyyymm"],
        how="left",
    )

    # count=NA bucket
    count_na = ds_with_count[ds_with_count["count"].isna()].copy()
    print(f"  count=NA keys: {len(count_na):,}")

    # For each count=NA key, find the NEAREST funda datadate for that gvkey
    # and compute the month gap
    print("\nInvestigating count=NA keys...", flush=True)

    # Get all funda datadates per gvkey
    gvkey_all_dates = funda_sorted[["gvkey", "datadate", "fyear", "count"]].copy()
    gvkey_all_dates["datadate_month"] = gvkey_all_dates["datadate"].dt.year * 100 + gvkey_all_dates["datadate"].dt.month

    # For each count=NA key, find nearest datadate
    count_na["month_int"] = count_na["month"].astype(int)
    # Merge with all dates to find the closest
    merged = count_na[["permno", "month_int", "gvkey"]].merge(
        gvkey_all_dates[["gvkey", "datadate", "fyear", "count", "datadate_month"]],
        on="gvkey",
        how="left",
    )
    # Compute month difference
    merged["ds_year"] = merged["month_int"] // 100
    merged["ds_month"] = merged["month_int"] % 100
    merged["dd_year"] = merged["datadate_month"] // 100
    merged["dd_month"] = merged["datadate_month"] % 100
    merged["month_diff"] = (merged["ds_year"] - merged["dd_year"]) * 12 + (merged["ds_month"] - merged["dd_month"])
    # Find nearest (abs min) — drop rows with NaN gvkey or NaN datadate first
    merged_valid = merged.dropna(subset=["gvkey", "datadate_month"]).copy()
    merged_valid["abs_diff"] = merged_valid["month_diff"].abs()
    idx = merged_valid.groupby(["permno", "month_int"])["abs_diff"].idxmin()
    nearest = merged_valid.loc[idx].copy()

    print(f"  nearest datadate found for {len(nearest):,} keys")

    # Analysis of month_diff distribution
    print("\n  month_diff distribution (ds_month - nearest_datadate_month):")
    print(nearest["month_diff"].describe())
    print()
    # Bucket the month_diff
    bins = [(-100, -24), (-24, -18), (-18, -12), (-12, -6), (-6, -1), (-1, 1), (1, 6), (6, 12), (12, 18), (18, 24), (24, 100)]
    for lo, hi in bins:
        n = ((nearest["month_diff"] >= lo) & (nearest["month_diff"] < hi)).sum()
        print(f"    [{lo:+d}, {hi:+d}): {n:,}")

    # Check: for count=NA keys, what is the nearest funda row's count?
    print("\n  nearest funda row count distribution:")
    print(nearest["count"].value_counts().sort_index().head(10))

    # Check: what is the nearest funda row's datadate month? (fiscal year-end distribution)
    print("\n  nearest funda datadate month distribution:")
    print(nearest["dd_month"].value_counts().sort_index())

    # Key question: how many count=NA keys have nearest datadate at count=1?
    nearest_count_1 = (nearest["count"] == 1).sum()
    print(f"\n  count=NA keys whose nearest funda row is count=1: {nearest_count_1:,} ({nearest_count_1/len(nearest)*100:.1f}%)")

    # Key question: for count=NA keys, does the ds month fall BEFORE or AFTER the expansion window?
    # Expansion window = July(fyear+1) to June(fyear+2) = months 7..18 after datadate year
    # If month_diff < 7 (i.e., ds month is before July of fyear+1), it's a TIMING LEAD
    # If month_diff > 18, it's a TIMING LAG
    # But we need to be careful: month_diff is relative to datadate, not to expansion start

    # Let's compute: for the nearest datadate, what is the ds month relative to the expansion window?
    # Expansion start = July of (fyear+1) = month_diff of 7 (if datadate is December)
    # But if datadate is not December, the expansion might be different

    # Actually, let's check: is the datadate always December?
    print("\n  funda datadate month distribution (all funda):")
    print(funda["datadate"].dt.month.value_counts().sort_index())

    # For non-December fiscal year-ends, the expansion logic changes
    # Let's check how many count=NA keys have a non-December nearest datadate
    non_dec = (nearest["dd_month"] != 12).sum()
    print(f"\n  count=NA keys with non-December nearest datadate: {non_dec:,} ({non_dec/len(nearest)*100:.1f}%)")

    # For December datadates, expansion = July(fyear+1) to June(fyear+2)
    # month_diff of 7 = July of fyear+1 (start of expansion)
    # month_diff of 18 = June of fyear+2 (end of expansion)
    dec_only = nearest[nearest["dd_month"] == 12].copy()
    print(f"\n  For December datadates only ({len(dec_only):,} keys):")
    print(f"    month_diff < 7 (BEFORE expansion window): {(dec_only['month_diff'] < 7).sum():,}")
    print(f"    month_diff 7-18 (within expansion window): {((dec_only['month_diff'] >= 7) & (dec_only['month_diff'] <= 18)).sum():,}")
    print(f"    month_diff > 18 (AFTER expansion window): {(dec_only['month_diff'] > 18).sum():,}")

    # Write report
    print("\nWriting report...", flush=True)
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)

    # Compute summary stats for report
    total_count_na = len(count_na)
    nearest_count1_pct = nearest_count_1 / len(nearest) * 100
    non_dec_pct = non_dec / len(nearest) * 100

    # month_diff buckets for report
    diff_buckets = {}
    for lo, hi in bins:
        n = ((nearest["month_diff"] >= lo) & (nearest["month_diff"] < hi)).sum()
        diff_buckets[f"[{lo:+d}, {hi:+d})"] = n

    # December-only analysis
    dec_before = (dec_only["month_diff"] < 7).sum()
    dec_within = ((dec_only["month_diff"] >= 7) & (dec_only["month_diff"] <= 18)).sum()
    dec_after = (dec_only["month_diff"] > 18).sum()

    lines = [
        "# cashdebt count=NA investigation — fiscal-year-end timing",
        "",
        "This report investigates the `count=NA` bucket from the cashdebt gap decomposition: datashare-only keys where the permno links to a gvkey via CCM, but the datashare month does not fall in any funda row's 12-month signal expansion window (July of fyear+1 to June of fyear+2).",
        "",
        "The goal is to determine whether these keys represent a **fiscal-year-end timing misalignment** between our panel and datashare, which would have implications for the replication study.",
        "",
        "## Methodology",
        "",
        "For each count=NA key:",
        "1. We have (permno, month) from datashare and gvkey from CCM",
        "2. We find the **nearest funda datadate** for that gvkey",
        "3. We compute `month_diff = datashare_month - nearest_datadate_month` (in months)",
        "4. We check whether the datashare month falls BEFORE, WITHIN, or AFTER our 12-month expansion window",
        "",
        "## Results",
        "",
        f"**Total count=NA keys:** {total_count_na:,}",
        "",
        "### 1. Nearest funda row's count",
        "",
        f"Of the {len(nearest):,} count=NA keys, **{nearest_count_1:,} ({nearest_count1_pct:.1f}%)** have their nearest funda row at `count=1` (the firm's first Compustat year).",
        "",
        "This is critical: it means most count=NA keys are **also first-year firms**, just like the count=1 bucket. The reason they appear as count=NA is that the 12-month expansion of the first funda row doesn't reach the datashare month.",
        "",
        "### 2. Month difference distribution",
        "",
        "`month_diff` = datashare_month − nearest_funda_datadate_month (in months):",
        "",
        "| range | count |",
        "|-------|------:|",
    ]
    for label, n in diff_buckets.items():
        lines.append(f"| {label} | {n:,} |")

    lines += [
        "",
        "### 3. Fiscal year-end distribution",
        "",
        f"**{non_dec:,} ({non_dec_pct:.1f}%)** of count=NA keys have a non-December nearest datadate. This is a significant share if non-zero, because our expansion logic assumes December fiscal year-ends.",
        "",
        "### 4. December datadates: before/within/after expansion window",
        "",
        f"For the {len(dec_only):,} count=NA keys whose nearest datadate is December:",
        "",
        "| position | count |",
        "|----------|------:|",
        f"| month_diff < 7 (BEFORE expansion starts) | {dec_before:,} |",
        f"| month_diff 7-18 (WITHIN expansion window) | {dec_within:,} |",
        f"| month_diff > 18 (AFTER expansion ends) | {dec_after:,} |",
        "",
        "If `dec_within` is non-zero, it means our expansion logic has a bug (these should have matched). If `dec_before` dominates, datashare uses an earlier signal month than our July(fyear+1). If `dec_after` dominates, datashare uses a later signal month.",
        "",
        "## 5. Interpretation",
        "",
        "See the printed console output for the exact numbers. The key question is whether the count=NA bucket represents:",
        "- **A timing misalignment** (datashare uses a different signal month than our July-June expansion), OR",
        "- **First-year firms with edge-case expansion** (the first funda row's expansion doesn't cover the datashare month), OR",
        "- **Non-December fiscal year-ends** (our December-centric expansion misses them)",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {OUT_MD}")


if __name__ == "__main__":
    main()
