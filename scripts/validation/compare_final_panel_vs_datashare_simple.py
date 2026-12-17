#!/usr/bin/env python3
"""Simple similarity table: final_panel_dl_blt.csv vs datashare.csv.

For each predictor, compute 4 monthly-aggregate metrics under each of
two month-key alignments (signal_yyyymm and target_yyyymm). One table.
Also writes one availability PNG per predictor under docs/gkx/availability_plots/.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: write PNGs without a display
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "dl_blt_Characters" / "outputs" / "panel" / "final_panel_dl_blt.csv"
DATASHARE = ROOT / "Supplementary_assistive_files" / "datashare.csv"
OUT_MD = ROOT / "docs" / "gkx" / "final_panel_vs_datashare_simple.md"
OUT_CSV = ROOT / "docs" / "gkx" / "final_panel_vs_datashare_simple.csv"
PLOT_DIR = ROOT / "docs" / "gkx" / "availability_plots"

MIN_PAIRS = 50
EXACT_TOL = 1e-4


def load_datashare() -> tuple[pd.DataFrame, list[str]]:
    """Read datashare.csv in chunks; keep permno + month (DATE // 100) + predictor cols."""
    frames = []
    for chunk in pd.read_csv(DATASHARE, chunksize=500_000, low_memory=False):
        chunk["permno"] = pd.to_numeric(chunk["permno"], errors="coerce").astype("Int64")
        chunk["month"] = (pd.to_numeric(chunk["DATE"], errors="coerce") // 100).astype("Int64")
        for c in chunk.columns:
            if c not in ("permno", "DATE", "month"):
                chunk[c] = pd.to_numeric(chunk[c], errors="coerce").astype("float32")
        frames.append(chunk.drop(columns=["DATE"]))
    ds = pd.concat(frames, ignore_index=True)
    preds = [c for c in ds.columns if c not in ("permno", "month")]
    return ds, preds


def load_panel(preds: list[str]) -> pd.DataFrame:
    """Read only the columns we need from the panel CSV."""
    usecols = ["permno", "signal_yyyymm", "target_yyyymm"] + preds
    frames = []
    for chunk in pd.read_csv(PANEL, usecols=usecols, chunksize=500_000, low_memory=False):
        chunk["permno"] = pd.to_numeric(chunk["permno"], errors="coerce").astype("Int64")
        chunk["signal_yyyymm"] = pd.to_numeric(chunk["signal_yyyymm"], errors="coerce").astype("Int64")
        chunk["target_yyyymm"] = pd.to_numeric(chunk["target_yyyymm"], errors="coerce").astype("Int64")
        for c in preds:
            chunk[c] = pd.to_numeric(chunk[c], errors="coerce").astype("float32")
        frames.append(chunk)
    return pd.concat(frames, ignore_index=True)


def monthly_spearman(joined: pd.DataFrame, a: str, b: str) -> list[float]:
    out = []
    for _, g in joined.groupby("month", sort=True):
        sub = g[[a, b]].dropna()
        if len(sub) < MIN_PAIRS:
            continue
        r = sub[a].corr(sub[b], method="spearman")
        if pd.notna(r):
            out.append(float(r))
    return out


def metrics_for_alignment(
    ds: pd.DataFrame, panel: pd.DataFrame, pred: str, panel_month_col: str
) -> dict:
    """Compute the 4 metrics for one predictor under one alignment (signal or target)."""
    ds_sub = ds[["permno", "month", pred]].rename(columns={pred: "dv"})
    pan_sub = panel[["permno", panel_month_col, pred]].rename(
        columns={panel_month_col: "month", pred: "pv"}
    )
    m = ds_sub.merge(pan_sub, on=["permno", "month"], how="inner").dropna(subset=["dv", "pv"])
    if len(m) < MIN_PAIRS:
        return {
            "med_rho": np.nan,
            "mean_rho": np.nan,
            "exact": np.nan,
            "round4": np.nan,
        }
    rhos = monthly_spearman(m, "pv", "dv")
    pv = m["pv"].astype("float64").to_numpy()
    dv = m["dv"].astype("float64").to_numpy()
    exact = float((np.abs(pv - dv) <= EXACT_TOL).mean())
    round4 = float((np.round(pv, 4) == np.round(dv, 4)).mean())
    return {
        "med_rho": float(np.median(rhos)) if rhos else np.nan,
        "mean_rho": float(np.mean(rhos)) if rhos else np.nan,
        "exact": exact,
        "round4": round4,
    }


def availability_through_time(ds: pd.DataFrame, panel: pd.DataFrame, pred: str) -> pd.DataFrame:
    """For one predictor, compute monthly counts under signal_yyyymm alignment."""
    ds_sub = ds[["permno", "month", pred]].rename(columns={pred: "dv"})
    pan_sub = panel[["permno", "signal_yyyymm", pred]].rename(
        columns={"signal_yyyymm": "month", pred: "pv"}
    )
    ds_total = ds_sub.dropna(subset=["dv"]).groupby("month").size().rename("datashare_total")
    pan_total = pan_sub.dropna(subset=["pv"]).groupby("month").size().rename("panel_total")
    m = ds_sub.merge(pan_sub, on=["permno", "month"], how="inner").dropna(subset=["dv", "pv"])
    matched = m.groupby("month").size().rename("matched")
    df = pd.concat([ds_total, pan_total, matched], axis=1).fillna(0).astype(int)
    df["datashare_only"] = df["datashare_total"] - df["matched"]
    df["panel_only"] = df["panel_total"] - df["matched"]
    return df.sort_index()


def plot_availability(pred: str, counts: pd.DataFrame) -> None:
    """Write availability_<pred>.png — 5 lines through time."""
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 5.5))
    months = counts.index.to_numpy()
    years = (months // 100) + (months % 100 - 1) / 12.0
    for col, color in [
        ("datashare_total", "tab:blue"),
        ("panel_total", "tab:orange"),
        ("matched", "tab:green"),
        ("datashare_only", "tab:red"),
        ("panel_only", "tab:purple"),
    ]:
        ax.plot(years, counts[col].to_numpy(), label=col, color=color, linewidth=1.4)
    ax.set_xlabel("Year (signal_yyyymm alignment)")
    ax.set_ylabel("Number of permnos (non-null)")
    ax.set_title(f"Availability & match counts through time — {pred}")
    ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()
    out = PLOT_DIR / f"availability_{pred}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main() -> None:
    print("Loading datashare...", flush=True)
    ds, preds = load_datashare()
    preds = [p for p in preds if p != "sic2"]

    panel_cols = set(pd.read_csv(PANEL, nrows=0).columns)
    present = [p for p in preds if p in panel_cols]
    missing = [p for p in preds if p not in panel_cols]

    print(f"Loading panel ({len(present)} predictors)...", flush=True)
    panel = load_panel(present)

    rows = []
    for i, p in enumerate(present, start=1):
        print(f"  [{i}/{len(present)}] {p}", flush=True)
        sig = metrics_for_alignment(ds, panel, p, "signal_yyyymm")
        tgt = metrics_for_alignment(ds, panel, p, "target_yyyymm")
        rows.append(
            {
                "datashare": p,
                "panel": p,
                "med_rho_sig": sig["med_rho"],
                "med_rho_tgt": tgt["med_rho"],
                "mean_rho_sig": sig["mean_rho"],
                "mean_rho_tgt": tgt["mean_rho"],
                "exact_sig": sig["exact"],
                "exact_tgt": tgt["exact"],
                "round4_sig": sig["round4"],
                "round4_tgt": tgt["round4"],
            }
        )
        counts = availability_through_time(ds, panel, p)
        plot_availability(p, counts)

    res = pd.DataFrame(rows)
    print(f"Wrote {len(present)} availability PNGs to {PLOT_DIR}", flush=True)

    if missing:
        print(f"Skipped (not in panel): {missing}", flush=True)

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(OUT_CSV, index=False)
    res = res.sort_values("datashare").reset_index(drop=True)
    fmt_cols = [
        "med_rho_sig",
        "med_rho_tgt",
        "mean_rho_sig",
        "mean_rho_tgt",
        "exact_sig",
        "exact_tgt",
        "round4_sig",
        "round4_tgt",
    ]
    md = res.copy()
    for c in fmt_cols:
        md[c] = md[c].map(lambda x: "---" if pd.isna(x) else f"{x:.4f}")
    lines = [
        "# final_panel_dl_blt.csv vs datashare.csv - simple comparison",
        "",
        f"- Panel: `{PANEL.name}`",
        f"- Datashare: `{DATASHARE.name}`",
        f"- Predictors compared: {len(res)} of {len(preds)} (sic2 excluded; missing: {len(missing)})",
        f"- Per-month Spearman over months with ≥ {MIN_PAIRS} paired obs.",
        f"- `exact` = |delta| ≤ {EXACT_TOL}; `round4` = round(x,4) equal.",
        f"- Availability plots: `docs/gkx/availability_plots/availability_<predictor>.png`",
        "",
        "| datashare | panel | med_rho_sig | med_rho_tgt | mean_rho_sig | mean_rho_tgt | exact_sig | exact_tgt | round4_sig | round4_tgt |",
        "|-----------|-------|------------:|------------:|-------------:|-------------:|----------:|----------:|-----------:|-----------:|",
    ]
    for _, r in md.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in md.columns) + " |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote: {OUT_MD}", flush=True)
    print(f"Wrote: {OUT_CSV}", flush=True)


if __name__ == "__main__":
    main()