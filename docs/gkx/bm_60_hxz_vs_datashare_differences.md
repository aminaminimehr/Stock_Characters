# bm / bm_ia: panel vs datashare — difference points

This document records every source of disagreement we found between the panel's `bm` / `bm_ia` (built in `Stock_Characters/dl_blt_Characters/annual_60_hxz/build_bm_60_hxz.py`) and `datashare.csv`'s `bm` / `bm_ia`, in terms of both cross-sectional correlation and permno availability per month. For each point it states the cause, the measured effect, and the resolution.

The goal of the rebuild was: keep the high cross-sectional correlation of the existing `build_annual.py` bm/bm_ia (which already matched datashare at ~0.97 / 0.935) while also reproducing datashare's sawtooth permno-availability pattern (the existing panel had a flat 12-month plateau).

Final result after all fixes:

| datashare col | panel col | med_rho_sig (Spearman) | exact_sig |
|--------------|-----------|----------------------:|----------:|
| bm | bm (existing) | 0.9709 | 0.6835 |
| bm | bm_60_hxz (new) | 0.9715 | 0.6835 |
| bm_ia | bm_ia (existing) | 0.9350 | 0.0027 |
| bm_ia | bm_ia_60_hxz (new) | 0.9356 | 0.0026 |

The new `bm_60_hxz` slightly beats the existing `bm` on correlation and now has the sawtooth availability; the existing `bm` keeps the flat plateau.

---

## 1. Monthly point-in-time ME vs December ME

- **Cause**: The first version of `build_bm_60_hxz.py` replicated Dacheng Xiu's `accounting_60_hxz.py`, which uses the point-in-time monthly CRSP ME as the denominator (`bm = book_equity / current_month_ME`). The existing `build_annual.py` (and datashare) use December ME held constant for 12 months.
- **Measured effect**: bm correlation 0.7978, bm_ia correlation 0.2942 (both poor).
- **Resolution**: Switch to December ME (sum per permco-year), June expansion to 12 months. This lifted bm to 0.9692 and bm_ia to 0.9364.

## 2. ffi49 vs SIC2 industry classification (bm_ia)

- **Cause**: Dacheng's code groups the bm_ia industry mean by Fama-French 49 (ffi49) and by annual `datadate`. `build_annual.py` groups by SIC2 (`sic // 100`) and by monthly `signal_yyyymm`.
- **Measured effect**: ffi49 version gave bm_ia correlation 0.2942; SIC2 version gives 0.9364.
- **Resolution**: Use SIC2 industry and monthly signal_yyyymm grouping, matching `build_annual.py` and datashare.

## 3. bm_ia industry mean restricted to active-only firms

- **Cause**: An intermediate version computed the bm_ia industry mean over only the active-universe firms (delisted removed) for that month.
- **Measured effect**: bm_ia correlation dropped from 0.935 to 0.42. The mean over a shrinking/rotating set of firms was too noisy.
- **Resolution**: Compute the industry mean over ALL firms (full June-expanded plateau, including delisted), then filter the OUTPUT rows to the active universe. This matches datashare, which appears to compute bm_ia before filtering to the active universe.

## 4. permco mapping (CCM lpermco vs CRSP-monthly mode)

- **Cause**: The cached CCM link table was pulled without `lpermco`, so permco was derived as the mode permco per permno from the CRSP monthly MSF cache. For ~1% of firms (single-permno, where CRSP-monthly permco disagrees with CCM lpermco) this assigned the wrong permco, so the December-ME merge found the wrong permco's ME.
- **Measured effect**: bm Spearman vs existing bm = 0.99997 but Pearson = 0.605 (the ~1% outliers had wildly wrong bm). Those outliers polluted the SIC2 industry mean and sank bm_ia to 0.42.
- **Resolution**: Re-pull CCM with `lpermco AS permco` and use it directly (overwrites the CCM cache). After this fix, bm_ia returned to 0.936.

## 5. shrcd filter on December ME

- **Cause**: The December ME was initially computed from a monthly CRSP cache pulled with `shrcd IN (10,11)`. `build_annual.py` pulls December ME with `exchcd IN (1,2,3)` only (no shrcd filter). For multi-permno permcos, the shrcd filter drops some permnos from the permco December-ME sum, shifting bm.
- **Measured effect**: Contributed to the ~1% outliers and the bm_ia degradation.
- **Resolution**: Pull a dedicated shrcd-free December ME (`exchcd 1-3` only) into cache `annual_60_hxz_crsp_dec_me_noshrcd.parquet`.

## 6. shrcd filter on the active universe (share code)

- **Cause**: The active CRSP monthly universe (used to drop delisted firm-months and create the sawtooth) was initially built from the same shrcd-10/11 monthly cache. Datashare (like `build_annual.py`'s `CRSP_EXCHCD = "1,2,3"`) uses the broader exchcd-1-3 universe with no shrcd filter. The shrcd filter dropped ~800 firms/month that datashare keeps (share codes 12, 15, etc. — ADRs, REITs, foreigners).
- **Measured effect**: panel bm count ~3120 vs datashare ~3922 at Jan 2021 (gap ~712/month mean; panel too low).
- **Resolution**: Pull a dedicated exchcd-1-3 (no shrcd) active universe into cache `annual_60_hxz_active_universe.parquet`. After this, panel rose to ~4262 (Jan 2021); gap shrank to ~155/month mean.

## 7. be > 0 and bm > 0 filters (negative / zero book equity)

- **Cause**: `build_annual.py` filters `book_equity > 0` and `bm > 0`. Datashare does NOT — it keeps negative and zero bm (3.41% of bm rows, min bm = -4.75; 103,699 non-positive rows). My pipeline was dropping those firms entirely.
- **Measured effect**: This was the dominant cause of the "datashare has, I lack" direction. At Jan 2021, 227 of 265 datashare-only firms had `be <= 0` in my Compustat funda; at Jan 2015, 173 of 235.
- **Resolution**: Drop both filters in `build_bm_60_hxz.py` — keep all firms with non-null book_equity and all finite bm (allowing negative/zero). Result: datashare-only shrank from 265 to 65 (Jan 2021) and from 235 to 94 (Jan 2015); bm correlation rose to 0.9715 and bm_ia held at 0.9356.

## 8. Compustat data vintage / funda cache (residual, not closed)

- **Cause**: My `annual_funda.parquet` cache and datashare's Compustat pull were taken at different times. Compustat restatements change `seq / ceq / at / lt` for the same gvkey-year, so the `be > 0` decision and the bm value flip for hundreds of firms. Also ~30-60 firms/month have no CCM-to-Compustat match via my link table (minor CCM link-criteria differences).
- **Measured effect**: This is now the dominant residual gap, in the "I have, datashare lacks" direction. At Jan 2021, ~645 firms have `be > 0` in my funda and December ME and are active, but datashare has no bm for them (panel_only = 645).
- **Resolution**: Not closed. Would require re-pulling Compustat funda to match datashare's exact build date, or accepting the ~150/month mean residual gap. Given correlation is already 0.9715 / 0.9356, this is likely not worth it.

## 9. December-ME calendar-year alignment for non-December FYE firms (minor)

- **Cause**: My rule uses December ME of the calendar year of the fiscal-year-end `datadate`. For non-December fiscal-year-end firms, datashare may use a different ME month (e.g., ME near the fiscal year end, or a 4-month lag as in Dacheng's code).
- **Measured effect**: Small. The datashare-only firms at Jan 2015 include ~90 non-December FYE firms (out of 235). After the be>0 fix this is a minor contributor.
- **Resolution**: Not separately closed; the December-ME convention is kept to match `build_annual.py`.

---

## Ruled out (NOT differentiators)

The following were tested and found NOT to explain the gap:

- **shrcd / exchcd of the firms themselves** — both the panel-only and datashare-only firms are predominantly shrcd 10/11 and exchcd 1-3. The issue was never that one side includes odd share codes the other lacks (after fix #6).
- **Valid returns (ret)** — requiring `ret not null` in the active universe leaves the count unchanged (every panel firm already has a valid return). Datashare's universe is not defined by a valid-return requirement.
- **June refresh convention** — both datashare and the panel show the same July step (datashare +321.7/month, panel +393.9/month average). Both use the HXZ June-availability convention (fiscal year Y available June Y+1); the convention is not a differentiator.
- **Fiscal-year timing (spread refreshes)** — investigated because datashare's within-year decline looked smoother, but the month-to-month delta analysis confirmed both have the July step.

## Summary of fixes applied to build_bm_60_hxz.py

1. Use December ME (not monthly point-in-time ME), June-expanded to 12 months. (point 1)
2. Use SIC2 industry and monthly signal_yyyymm grouping for bm_ia. (point 2)
3. Compute bm_ia industry mean over ALL firms (full plateau), then filter output to active universe. (point 3)
4. Pull CCM with `lpermco AS permco` and use it directly for the December-ME merge. (point 4)
5. Pull a shrcd-free December ME (`exchcd 1-3` only). (point 5)
6. Pull an exchcd-1-3 (no shrcd) active monthly universe for the sawtooth filter. (point 6)
7. Drop the `be > 0` and `bm > 0` filters; keep all firms with non-null book_equity and finite bm (incl. negative/zero), matching datashare. (point 7)

Point 8 (Compustat vintage) and point 9 (non-December FYE alignment) are not closed; they are the residual ~150/month mean gap.

## Files and caches

- Script: `Stock_Characters/dl_blt_Characters/annual_60_hxz/build_bm_60_hxz.py`
- Output: `Stock_Characters/dl_blt_Characters/outputs/characters/bm_60_hxz.parquet`
- Merge: `Stock_Characters/dl_blt_Characters/annual_60_hxz/merge_into_final_panel.py` (writes `bm_60_hxz`, `bm_ia_60_hxz` into `final_panel_dl_blt.csv`)
- Validation: `Stock_Characters/scripts/validation/compare_bm_variants_vs_datashare.py` (writes `docs/gkx/bm_variants_vs_datashare.md` and availability PNGs)
- New WRDS caches: `annual_60_hxz_crsp_dec_me_noshrcd.parquet` (shrcd-free December ME), `annual_60_hxz_active_universe.parquet` (exchcd-1-3 active universe). The CCM cache `annual_ccm_links.parquet` was re-pulled with `lpermco AS permco`.


