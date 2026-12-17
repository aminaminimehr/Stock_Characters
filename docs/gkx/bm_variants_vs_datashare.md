# bm / bm_ia variants vs datashare

- Panel: `final_panel_dl_blt.csv`
- Datashare: `datashare.csv`
- Per-month Spearman over months with >= 50 paired obs.
- `exact` = |delta| <= 0.0001; `round4` = round(x,4) equal.
- Availability plots in `docs/gkx/availability_plots/` (4 PNGs).

| datashare | panel | label | med_rho_sig | med_rho_tgt | mean_rho_sig | mean_rho_tgt | exact_sig | exact_tgt | round4_sig | round4_tgt |
|-----------|-------|-------|------------:|------------:|-------------:|-------------:|----------:|----------:|-----------:|-----------:|
| bm | bm | bm (existing) | 0.9709 | 0.9678 | 0.9688 | 0.9552 | 0.6835 | 0.6161 | 0.6789 | 0.6120 |
| bm | bm_60_hxz | bm_60_hxz (Dacheng) | 0.9715 | 0.9686 | 0.9697 | 0.9566 | 0.6822 | 0.6157 | 0.6777 | 0.6115 |
| bm_ia | bm_ia | bm_ia (existing) | 0.9350 | 0.9286 | 0.9151 | 0.9026 | 0.0027 | 0.0022 | 0.0023 | 0.0019 |
| bm_ia | bm_ia_60_hxz | bm_ia_60_hxz (Dacheng) | 0.9356 | 0.9277 | 0.9139 | 0.9002 | 0.0029 | 0.0023 | 0.0024 | 0.0019 |
