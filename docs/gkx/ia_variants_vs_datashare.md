# cfp_ia / pchcapx_ia variants vs datashare

- Panel: `final_panel_dl_blt.csv`
- Datashare: `datashare.csv`
- Per-month Spearman over months with >= 50 paired obs.
- `exact` = |delta| <= 0.0001; `round4` = round(x,4) equal.
- Availability plots in `docs/gkx/availability_plots/` (4 PNGs).

| datashare | panel | label | med_rho_sig | med_rho_tgt | mean_rho_sig | mean_rho_tgt | exact_sig | exact_tgt | round4_sig | round4_tgt |
|-----------|-------|-------|------------:|------------:|-------------:|-------------:|----------:|----------:|-----------:|-----------:|
| cfp_ia | cfp_ia | cfp_ia (existing) | 0.8938 | 0.8429 | 0.7145 | 0.6841 | 0.0287 | 0.0265 | 0.0240 | 0.0222 |
| cfp_ia | cfp_ia_60_hxz | cfp_ia_60_hxz (rebuilt) | 0.9129 | 0.8829 | 0.8463 | 0.8053 | 0.0333 | 0.0307 | 0.0280 | 0.0259 |
| pchcapx_ia | pchcapx_ia | pchcapx_ia (existing) | 0.8354 | 0.7845 | 0.7924 | 0.7278 | 0.0294 | 0.0272 | 0.0294 | 0.0272 |
| pchcapx_ia | pchcapx_ia_60_hxz | pchcapx_ia_60_hxz (rebuilt) | 0.8998 | 0.8691 | 0.8843 | 0.8141 | 0.0391 | 0.0361 | 0.0388 | 0.0358 |
