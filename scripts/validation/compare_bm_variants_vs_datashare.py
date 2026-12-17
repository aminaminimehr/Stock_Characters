"""Compare 4 bm/bm_ia panel variants against datashare's bm and bm_ia.

Pairs compared (datashare_col -> panel_col):
  bm      -> bm           (your existing, December-ME)
  bm      -> bm_60_hxz    (Dacheng's, monthly point-in-time ME)
  bm_ia   -> bm_ia        (your existing, SIC2 / monthly signal_yyyymm)
  bm_ia   -> bm_ia_60_hxz (Dacheng's, ffi49 / by annual datadate)

For each pair, compute (under signal_yyyymm and target_yyyymm alignment):
  - median monthly Spearman rho
  - mean monthly Spearman rho
  - exact-match share (|delta| <= 1e-4)
  - round-4 match share

Also writes one availability PNG per pair showing through time:
  datashare_total, panel_total, matched, datashare_only, panel_only.

Outputs:
  docs/gkx/bm_variants_vs_datashare.md
  docs/gkx/bm_variants_vs_datashare.csv
  docs/gkx/availability_plots/availability_bm__panel_bm.png
  docs/gkx/availability_plots/availability_bm__panel_bm_60_hxz.png
  docs/gkx/availability_plots/availability_bm_ia__panel_bm_ia.png
  docs/gkx/availability_plots/availability_bm_ia__panel_bm_ia_60_hxz.png
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "dl_blt_Characters" / "outputs" / "panel" / "final_panel_dl_blt.csv"
DATASHARE = ROOT / "Supplementary_assistive_files" / "datashare.csv"
OUT_MD = ROOT / "docs" / "gkx" / "bm_variants_vs_datashare.md"
OUT_CSV = ROOT / "docs" / "gkx" / "bm_variants_vs_datashare.csv"
PLOT_DIR = ROOT / "docs" / "gkx" / "availability_plots"

MIN_PAIRS = 50
EXACT_TOL = 1e-4

# (datashare_col, panel_col, label)
PAIRS = [
    ("bm", "bm", "bm (existing)"),
    ("bm", "bm_60_hxz", "bm_60_hxz (Dacheng)"),
    ("bm_ia", "bm_ia", "bm_ia (existing)"),
    ("bm_ia", "bm_ia_60_hxz", "bm_ia_60_hxz (Dacheng)"),
]


def load_datashare(cols):
    frames = []
    for chunk in pd.read_csv(DATASHARE, usecols=["permno", "DATE"] + cols, chunksize=500_000, low_memory=False):
        chunk["permno"] = pd.to_numeric(chunk["permno"], errors="coerce").astype("Int64")
        chunk["month"] = (pd.to_numeric(chunk["DATE"], errors="coerce") // 100).astype("Int64")
        for c in cols:
            chunk[c] = pd.to_numeric(chunk[c], errors="coerce").astype("float32")
        frames.append(chunk.drop(columns=["DATE"]))
    return pd.concat(frames, ignore_index=True)


def load_panel(cols):
    usecols = ["permno", "signal_yyyymm", "target_yyyymm"] + cols
    frames = []
    for chunk in pd.read_csv(PANEL, usecols=usecols, chunksize=500_000, low_memory=False):
        chunk["permno"] = pd.to_numeric(chunk["permno"], errors="coerce").astype("Int64")
        chunk["signal_yyyymm"] = pd.to_numeric(chunk["signal_yyyymm"], errors="coerce").astype("Int64")
        chunk["target_yyyymm"] = pd.to_numeric(chunk["target_yyyymm"], errors="coerce").astype("Int64")
        for c in cols:
            chunk[c] = pd.to_numeric(chunk[c], errors="coerce").astype("float32")
        frames.append(chunk)
    return pd.concat(frames, ignore_index=True)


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


def metrics_for_alignment(ds, panel, ds_col, panel_col, panel_month_col):
    ds_sub = ds[["permno", "month", ds_col]].rename(columns={ds_col: "dv"})
    pan_sub = panel[["permno", panel_month_col, panel_col]].rename(
        columns={panel_month_col: "month", panel_col: "pv"}
    )
    m = ds_sub.merge(pan_sub, on=["permno", "month"], how="inner").dropna(subset=["dv", "pv"])
    if len(m) < MIN_PAIRS:
        return {"med_rho": np.nan, "mean_rho": np.nan, "exact": np.nan, "round4": np.nan}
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


def availability_through_time(ds, panel, ds_col, panel_col):
    ds_sub = ds[["permno", "month", ds_col]].rename(columns={ds_col: "dv"})
    pan_sub = panel[["permno", "signal_yyyymm", panel_col]].rename(
        columns={"signal_yyyymm": "month", panel_col: "pv"}
    )
    ds_total = ds_sub.dropna(subset=["dv"]).groupby("month").size().rename("datashare_total")
    pan_total = pan_sub.dropna(subset=["pv"]).groupby("month").size().rename("panel_total")
    m = ds_sub.merge(pan_sub, on=["permno", "month"], how="inner").dropna(subset=["dv", "pv"])
    matched = m.groupby("month").size().rename("matched")
    df = pd.concat([ds_total, pan_total, matched], axis=1).fillna(0).astype(int)
    df["datashare_only"] = df["datashare_total"] - df["matched"]
    df["panel_only"] = df["panel_total"] - df["matched"]
    return df.sort_index()


def plot_availability(label, counts):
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
    ax.set_title(f"Availability & match counts through time — {label}")
    ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()
    safe = label.replace(" ", "_").replace("(", "").replace(")", "")
    out = PLOT_DIR / f"availability_{safe}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main():
    ds_cols = sorted({p[0] for p in PAIRS})
    panel_cols = sorted({p[1] for p in PAIRS})

    print(f"Loading datashare ({ds_cols})...", flush=True)
    ds = load_datashare(ds_cols)
    print(f"  datashare rows={len(ds):,}", flush=True)

    print(f"Loading panel ({panel_cols})...", flush=True)
    panel = load_panel(panel_cols)
    print(f"  panel rows={len(panel):,}", flush=True)

    rows = []
    for ds_col, panel_col, label in PAIRS:
        print(f"Comparing datashare[{ds_col}] vs panel[{panel_col}]...", flush=True)
        sig = metrics_for_alignment(ds, panel, ds_col, panel_col, "signal_yyyymm")
        tgt = metrics_for_alignment(ds, panel, ds_col, panel_col, "target_yyyymm")
        counts = availability_through_time(ds, panel, ds_col, panel_col)
        png = plot_availability(f"{ds_col}__panel_{panel_col}", counts)
        print(f"  med_rho_sig={sig['med_rho']:.4f}  med_rho_tgt={tgt['med_rho']:.4f}  -> {png.name}", flush=True)
        rows.append({
            "datashare": ds_col,
            "panel": panel_col,
            "label": label,
            "med_rho_sig": sig["med_rho"],
            "med_rho_tgt": tgt["med_rho"],
            "mean_rho_sig": sig["mean_rho"],
            "mean_rho_tgt": tgt["mean_rho"],
            "exact_sig": sig["exact"],
            "exact_tgt": tgt["exact"],
            "round4_sig": sig["round4"],
            "round4_tgt": tgt["round4"],
        })

    res = pd.DataFrame(rows)
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(OUT_CSV, index=False)
    fmt_cols = ["med_rho_sig","med_rho_tgt","mean_rho_sig","mean_rho_tgt",
                "exact_sig","exact_tgt","round4_sig","round4_tgt"]
    md = res.copy()
    for c in fmt_cols:
        md[c] = md[c].map(lambda x: "---" if pd.isna(x) else f"{x:.4f}")
    lines = [
        "# bm / bm_ia variants vs datashare",
        "",
        f"- Panel: `{PANEL.name}`",
        f"- Datashare: `{DATASHARE.name}`",
        f"- Per-month Spearman over months with >= {MIN_PAIRS} paired obs.",
        f"- `exact` = |delta| <= {EXACT_TOL}; `round4` = round(x,4) equal.",
        f"- Availability plots in `docs/gkx/availability_plots/` (4 PNGs).",
        "",
        "| datashare | panel | label | med_rho_sig | med_rho_tgt | mean_rho_sig | mean_rho_tgt | exact_sig | exact_tgt | round4_sig | round4_tgt |",
        "|-----------|-------|-------|------------:|------------:|-------------:|-------------:|----------:|----------:|-----------:|-----------:|",
    ]
    for _, r in md.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in md.columns) + " |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote: {OUT_MD}", flush=True)
    print(f"Wrote: {OUT_CSV}", flush=True)


if __name__ == "__main__":
    main()