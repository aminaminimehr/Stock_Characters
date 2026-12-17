"""Compare rebuilt annual.parquet vs datashare (before: final_panel_dl_blt.csv).

Writes docs/gkx/annual_parquet_vs_datashare.md, .csv, and availability PNGs for key chars.
Includes SAS-bug-following variants (cfp_ia_60_hxz, pchcapx_ia_60_hxz) when present in the panel.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATASHARE = ROOT / "Supplementary_assistive_files" / "datashare.csv"
PANEL_CSV = ROOT / "dl_blt_Characters" / "outputs" / "panel" / "final_panel_dl_blt.csv"
ANNUAL_PQ = ROOT / "dl_blt_Characters" / "outputs" / "characters" / "annual.parquet"
OUT_MD = ROOT / "docs" / "gkx" / "annual_parquet_vs_datashare.md"
OUT_CSV = ROOT / "docs" / "gkx" / "annual_parquet_vs_datashare.csv"
PLOT_DIR = ROOT / "docs" / "gkx" / "availability_plots"

MIN_PAIRS = 50
EXACT_TOL = 1e-4
PLOT_CHARS = ["bm", "bm_ia", "operprof", "cfp", "cfp_ia", "pchcapx_ia", "chpmia", "chempia", "ep", "grcapx"]

BUG_PAIRS = [
    ("cfp_ia", "cfp_ia_60_hxz", "cfp_ia (SAS lag bug variant)"),
    ("pchcapx_ia", "pchcapx_ia_60_hxz", "pchcapx_ia (SAS capx-lag variant)"),
]

PERIODS = [(1965, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2018), (2019, 2021)]


def monthly_spearman(joined, a, b):
    out = []
    for _, g in joined.groupby("month", sort=True):
        sub = g[[a, b]].dropna()
        if len(sub) < MIN_PAIRS:
            continue
        r = sub[a].corr(sub[b], method="spearman")
        if pd.notna(r):
            out.append(float(r))
    return out


def metrics(ds, pan, ds_col, pan_col, month_col="signal_yyyymm"):
    dsub = ds[["permno", "month", ds_col]].rename(columns={ds_col: "dv"})
    psub = pan[["permno", month_col, pan_col]].rename(columns={month_col: "month", pan_col: "pv"})
    m = dsub.merge(psub, on=["permno", "month"], how="inner").dropna(subset=["dv", "pv"])
    if len(m) < MIN_PAIRS:
        return dict(med_rho=np.nan, mean_rho=np.nan, exact=np.nan, round4=np.nan)
    rhos = monthly_spearman(m, "pv", "dv")
    pv = m["pv"].to_numpy(dtype="float64")
    dv = m["dv"].to_numpy(dtype="float64")
    return {
        "med_rho": float(np.median(rhos)) if rhos else np.nan,
        "mean_rho": float(np.mean(rhos)) if rhos else np.nan,
        "exact": float((np.abs(pv - dv) <= EXACT_TOL).mean()),
        "round4": float((np.round(pv, 4) == np.round(dv, 4)).mean()),
    }


def availability_period(ds, pan, ds_col, pan_col):
    d = ds[["permno", "month", ds_col]].rename(columns={ds_col: "dv"})
    p = pan[["permno", "signal_yyyymm", pan_col]].rename(columns={"signal_yyyymm": "month", pan_col: "pv"})
    m = d.merge(p, on=["permno", "month"], how="outer")
    m["year"] = m["month"] // 100
    rows = []
    for y0, y1 in PERIODS:
        sub = m[(m["year"] >= y0) & (m["year"] <= y1)]
        nm = sub["month"].nunique() or 1
        d_ok = sub["dv"].notna()
        p_ok = sub["pv"].notna()
        rows.append({
            "period": f"{y0}-{str(y1)[-2:]}",
            "ds_avg": d_ok.sum() / nm,
            "pan_avg": p_ok.sum() / nm,
            "matched": (d_ok & p_ok).sum() / nm,
            "ds_only": (d_ok & ~p_ok).sum() / nm,
            "pan_only": (~d_ok & p_ok).sum() / nm,
        })
    return pd.DataFrame(rows)


def plot_availability(ds, pan, ds_col, pan_col, label, out_name):
    d = ds[["permno", "month", ds_col]].rename(columns={ds_col: "dv"})
    p = pan[["permno", "signal_yyyymm", pan_col]].rename(columns={"signal_yyyymm": "month", pan_col: "pv"})
    ds_total = d.dropna(subset=["dv"]).groupby("month").size().rename("datashare_total")
    pan_total = p.dropna(subset=["pv"]).groupby("month").size().rename("panel_total")
    inner = d.merge(p, on=["permno", "month"], how="inner").dropna(subset=["dv", "pv"])
    matched = inner.groupby("month").size().rename("matched")
    only_ds = d.merge(p, on=["permno", "month"], how="left")
    only_ds = only_ds[only_ds["dv"].notna() & only_ds["pv"].isna()].groupby("month").size().rename("datashare_only")
    only_pan = p.merge(d, on=["permno", "month"], how="left")
    only_pan = only_pan[only_pan["pv"].notna() & only_pan["dv"].isna()].groupby("month").size().rename("panel_only")
    ts = pd.concat([ds_total, pan_total, matched, only_ds, only_pan], axis=1).fillna(0)
    ts = ts[(ts.index >= 196501) & (ts.index <= 202112)]
    fig, ax = plt.subplots(figsize=(12, 4))
    for col, color in [
        ("datashare_total", "C0"),
        ("panel_total", "C1"),
        ("matched", "C2"),
        ("datashare_only", "C3"),
        ("panel_only", "C4"),
    ]:
        if col in ts.columns:
            ax.plot(ts.index // 100 + (ts.index % 100) / 12, ts[col], label=col, color=color, linewidth=1)
    ax.set_title(f"Availability — {label}")
    ax.set_xlabel("Year (signal_yyyymm)")
    ax.set_ylabel("Number of permnos (non-null)")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_DIR / out_name, dpi=120)
    plt.close(fig)


def main():
    import pyarrow.parquet as pq

    skip = {"permno", "signal_yyyymm", "target_yyyymm", "date", "exchcd", "shrcd", "sic", "permco"}
    annual_cols = [c for c in pq.read_schema(str(ANNUAL_PQ)).names if c not in skip]
    pan_head = pd.read_csv(PANEL_CSV, nrows=0).columns.tolist()
    ds_head = pd.read_csv(DATASHARE, nrows=0).columns.tolist()
    chars = sorted(set(annual_cols) & set(ds_head) & set(pan_head))

    ds_frames = []
    for chunk in pd.read_csv(DATASHARE, usecols=["permno", "DATE"] + chars, chunksize=500_000, low_memory=False):
        chunk["month"] = (pd.to_numeric(chunk["DATE"], errors="coerce") // 100).astype("int64")
        chunk["permno"] = chunk["permno"].astype("int64")
        ds_frames.append(chunk.drop(columns=["DATE"]))
    ds = pd.concat(ds_frames, ignore_index=True)

    annual = pd.read_parquet(ANNUAL_PQ, columns=["permno", "signal_yyyymm"] + chars)
    annual["permno"] = annual["permno"].astype("int64")
    annual = annual.drop_duplicates(["permno", "signal_yyyymm"], keep="last")

    bug_panel_cols = [p for _, p, _ in BUG_PAIRS if p in pan_head]
    panel_use = list(dict.fromkeys(["permno", "signal_yyyymm"] + chars + bug_panel_cols))
    panel = pd.read_csv(PANEL_CSV, usecols=panel_use, low_memory=False)
    panel["permno"] = panel["permno"].astype("int64")
    panel = panel.drop_duplicates(["permno", "signal_yyyymm"], keep="last")

    rows = []
    for c in chars:
        before = metrics(ds, panel, c, c)
        after = metrics(ds, annual, c, c)
        rows.append({
            "datashare": c,
            "before_panel": "final_panel_dl_blt",
            "after_panel": "annual.parquet (rebuilt)",
            "med_rho_before": before["med_rho"],
            "med_rho_after": after["med_rho"],
            "mean_rho_before": before["mean_rho"],
            "mean_rho_after": after["mean_rho"],
            "exact_before": before["exact"],
            "exact_after": after["exact"],
        })

    for ds_c, pan_c, label in BUG_PAIRS:
        if ds_c in ds.columns and pan_c in panel.columns:
            m = metrics(ds, panel, ds_c, pan_c)
            rows.append({
                "datashare": ds_c,
                "before_panel": label,
                "after_panel": "annual.parquet (rebuilt)",
                "med_rho_before": m["med_rho"],
                "med_rho_after": metrics(ds, annual, ds_c, ds_c)["med_rho"],
                "mean_rho_before": m["mean_rho"],
                "mean_rho_after": metrics(ds, annual, ds_c, ds_c)["mean_rho"],
                "exact_before": m["exact"],
                "exact_after": metrics(ds, annual, ds_c, ds_c)["exact"],
            })

    summary = pd.DataFrame(rows).sort_values("datashare")
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUT_CSV, index=False)

    lines = [
        "# annual.parquet (rebuilt) vs datashare",
        "",
        f"- Datashare: `{DATASHARE.relative_to(ROOT)}`",
        f"- Before: `{PANEL_CSV.relative_to(ROOT)}`",
        f"- After: `{ANNUAL_PQ.relative_to(ROOT)}`",
        "",
        "Spearman uses `signal_yyyymm` alignment; exact match is indicative (annual.parquet is not winsorized).",
        "",
        summary.round(4).to_markdown(index=False),
        "",
        "## Availability by period (selected)",
        "",
    ]
    for c in PLOT_CHARS:
        if c not in chars:
            continue
        bef = availability_period(ds, panel, c, c)
        aft = availability_period(ds, annual, c, c)
        lines.append(f"### {c}")
        lines.append("")
        lines.append("**Before (final_panel)**")
        num = ["ds_avg", "pan_avg", "matched", "ds_only", "pan_only"]
        bef_fmt = bef.copy()
        aft_fmt = aft.copy()
        for col in num:
            bef_fmt[col] = bef_fmt[col].round(0).astype(int)
            aft_fmt[col] = aft_fmt[col].round(0).astype(int)
        lines.append(bef_fmt.to_markdown(index=False))
        lines.append("")
        lines.append("**After (annual.parquet)**")
        lines.append(aft_fmt.to_markdown(index=False))
        lines.append("")
        plot_availability(ds, annual, c, c, f"{c} (rebuilt annual.parquet)", f"availability_{c}__annual_rebuilt.png")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_MD}")
    print(f"Wrote {OUT_CSV}")
    print(f"Plots under {PLOT_DIR}")


if __name__ == "__main__":
    main()