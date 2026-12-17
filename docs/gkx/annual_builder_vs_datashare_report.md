# Annual builder vs datashare — integration report

This document records what was merged from the `annual_60_hxz` diagnostic work into the main pipeline builder [`dl_blt_Characters/annual/build_annual.py`](../../dl_blt_Characters/annual/build_annual.py), what was **deliberately not** copied from Green’s SAS (known bugs), and measured before/after effects. Full numeric tables live in [`annual_parquet_vs_datashare.md`](annual_parquet_vs_datashare.md) and [`annual_parquet_vs_datashare.csv`](annual_parquet_vs_datashare.csv).

## Summary

| Area | Change | Effect |
|------|--------|--------|
| CRSP universe | Drop annual rows when the stock is not in exchcd 1–3 CRSP in the **previous** month (`ANNUAL_UNIVERSE_LAG=1`) | Removes delisted carry-forward; **cfp** panel-only falls from ~512 to ~55 firms/month (1990–99) |
| bm | Allow negative/zero book equity and bm | **bm** med ρ 0.9709 → 0.9714; availability closer to datashare |
| bm_ia | Industry mean on full June plateau, then universe filter | **bm_ia** med ρ 0.9350 → 0.9357 |
| sic2 | Zero-padded 4-digit SIC (`0100` → `"01"`) | Shifts industry-adjusted chars (herf, tb, IA family) |
| capx | Impute, then firm-level lags; no `lag_capx > 0` gate | **grcapx** med ρ 0.9906 → 0.9820; **pchcapx_ia** availability much better post-1990 |
| pchcapx_ia | No null on first CCM-linked row | Aligns with SAS (only `pchcapx` nulled at first Compustat year) |
| cfp / cfp_ia | **Keep** firm-level `groupby(gvkey).shift` lags | Economically correct; see §3 |

Rebuilt output: `dl_blt_Characters/outputs/characters/annual.parquet` (~3.29M rows after universe filter). The experimental `annual_60_hxz/` builders and `*_60_hxz` columns in `final_panel_dl_blt.csv` are unchanged for comparison history.

---

## 1. Rules merged into `build_annual.py`

### 1.1 Active CRSP universe (all annual-derived monthly rows)

After Green June / rolling expansion, HXZ June expansion, and outer merge of `bm`, `bm_ia`, and `operprof`, the panel is intersected with exchcd 1–3 months that have a valid CRSP price. With `ANNUAL_UNIVERSE_LAG = 1` in [`config/conventions.py`](../../dl_blt_Characters/config/conventions.py), signal month **t** is kept only if the permno is on CRSP in month **t−1** (closer to datashare’s habit of running one month past the last return month).

**Measured (cfp, avg firms/month):**

| Period | panel_only before | panel_only after |
|--------|------------------:|-----------------:|
| 1990–99 | 512 | 55 |
| 2000–09 | 582 | 35 |
| 2010–18 | 338 | 23 |

**Cause:** The old pipeline carried fiscal values through months 7–19 after `datadate` even when the stock had delisted (~7–10% of the cross-section had annual data but no return). Those rows also entered winsorization and median imputation in `build_impute_rank.py`.

### 1.2 bm and bm_ia (HXZ block)

- December ME per permco-year (exchcd 1–3, no shrcd filter), seeded from cache `annual_60_hxz_crsp_dec_me_noshrcd.parquet` when needed.
- Removed `book_equity > 0` and `bm > 0` filters so negative/zero bm firms match datashare (~3.4% of bm rows).
- `bm_ia`: mean over all June-expanded bm rows by (SIC2, `signal_yyyymm`), then universe filter (same order as `build_bm_60_hxz.py`).
- Reuses cached CCM with `lpermco AS permco` (no second WRDS pull).

### 1.3 sic2 and industry-adjusted Green characters

`sic2` is now `substr` of a zero-padded 4-character SIC string, matching SAS `substr(sic,1,2)`. This affects `sic2` itself and every `(sic2, fyear)` industry demeaning step (`cfp_ia`, `pchcapx_ia`, `herf`, `tb`, etc.).

### 1.4 capx, pchcapx, grcapx, pchcapx_ia

Order matches economically sensible construction (and differs from SAS in §3.2):

1. Impute missing `capx` as `ppent - lag_ppent` (firm-level, `count >= 2`).
2. `pchcapx = (capx - lag_capx) / lag_capx` with lags taken **after** imputation; no positivity filter on the lag.
3. `grcapx` uses `lag2` of imputed `capx`.
4. `pchcapx_ia` is **not** set to missing on the first CCM-linked row (only `pchcapx` is nulled at the firm’s first Compustat year).

**pchcapx_ia availability (avg firms/month, panel_only):**

| Period | before | after |
|--------|-------:|------:|
| 1990–99 | 447 | 75 |
| 2000–09 | 530 | 70 |
| 2010–18 | 310 | 40 |

Med Spearman vs datashare: 0.835 → 0.819 (correct lags); the SAS-mimicking `pchcapx_ia_60_hxz` column in the old panel reached 0.900 by also using conditional `lag(ppent)`.

### 1.5 operprof

Formula unchanged; universe filter applied. `operprof` med ρ unchanged at 0.9575. The `book_equity_op > 0` filter is **still** in place (dropping it was not required for availability; can be revisited).

### 1.6 Offline / cache behaviour

- WRDS connects only on cache miss.
- Age is computed from the in-memory funda sort (`cumcount + 1`); separate age WRDS pull removed.
- Active universe cache: `annual_active_universe.parquet` (seeded from `annual_60_hxz_active_universe.parquet`).
- CRSP alignment metadata can be built from `excess_msf.parquet` when `annual_crsp_monthly.parquet` is absent.

---

## 2. SAS behaviour we intentionally do **not** replicate

### 2.1 Cross-firm `lag()` for first-year cfp (pre-oancf)

**SAS** (`Related_to_Dachengs_EAPVML_paper.sas`, ~lines 368–369): row-level `lag(act)`, etc., without `first.gvkey` guards; `cfp` is not in the `req` array nulled at `count=1`. Before ~1988, when `oancf` is missing, first-year firms get a spurious non-missing `cfp` built from the **previous firm’s** balance sheet.

**Our builder:** `groupby("gvkey").shift(1)` — first Compustat year has missing lags, so `cfp` / `cfp_ia` are missing when `oancf` is absent.

**Cost of doing the right thing:**

| Metric | cfp_ia_60_hxz (SAS-like) | annual.parquet (correct lags) |
|--------|-------------------------:|------------------------------:|
| med Spearman vs datashare | 0.9129 | 0.8973 |
| 1980–89 ds_only (cfp_ia, firms/mo) | ~382 | ~385 |

We accept the small **correlation** loss and keep the **1980–89 datashare-only** gap rather than contaminate ranks with cross-firm lags. Post-1990 **availability** for `cfp_ia` is dominated by the universe fix, not this issue.

### 2.2 Conditional `lag(ppent)` inside `if missing(capx)`

**SAS** (~line 410): `lag(ppent)` only advances on rows where capx is imputed, so the imputed capx can reference another firm’s ppent.

**Our builder:** firm-level `lag_ppent` after imputation.

Reproducing the SAS quirk in `pchcapx_ia_60_hxz` raised med ρ to **0.8998** vs **0.8192** for the correct builder — we keep the correct construction even though datashare was built with the quirk.

---

## 3. Residual gaps (not closed by this merge)

1. **Datashare after 2019:** Accounting coverage in datashare stops updating for newly listed firms (e.g. Dec 2021: 0 of 525 stocks listed in 2020 have annual data in datashare vs most older cohorts still refreshed). Panel still carries Compustat → large **panel_only** in 2019–21 (~520 firms/month for cfp_ia) that is not fixable without datashare’s exact vintage/link snapshot.

2. **~300 permnos datashare-only (1990–2018):** Mostly firms the cached CCM link table does not cover or link windows that miss the fiscal year; not the annual formula layer.

3. **Compustat funda cache vintage:** `annual_funda.parquet` pull date may differ from datashare’s snapshot (restatements flip `be` sign filters for hundreds of firms). Documented in [`bm_60_hxz_vs_datashare_differences.md`](bm_60_hxz_vs_datashare_differences.md) point 8.

4. **SAS source ≠ datashare executable:** The provided SAS filters `shrcd in (10,11)` while datashare includes other share codes; we align to exchcd 1–3 without shrcd filter. Exact datashare row order for `lag()` was never reproduced.

5. **Pipeline wiring:** `panel/build_panel.py` writes `final_panel.csv`; imputation/validation still read `final_panel_dl_blt.csv`. Rebuilding the full 95-character panel requires re-running all category builders with WRDS.

---

## 4. Validation artifacts

| Artifact | Purpose |
|----------|---------|
| [`scripts/validation/compare_annual_parquet_vs_datashare.py`](../../scripts/validation/compare_annual_parquet_vs_datashare.py) | Before (`final_panel_dl_blt`) vs after (`annual.parquet`) correlation and availability |
| [`docs/gkx/annual_parquet_vs_datashare.md`](annual_parquet_vs_datashare.md) | Tables + period breakdowns |
| [`docs/gkx/availability_plots/availability_*__annual_rebuilt.png`](availability_plots/) | Time series for bm, bm_ia, operprof, cfp, cfp_ia, pchcapx_ia, … |

**Headline correlations (signal month, med Spearman):**

| datashare | before panel | after `annual.parquet` |
|-----------|-------------:|-----------------------:|
| bm | 0.9709 | 0.9714 |
| bm_ia | 0.9350 | 0.9357 |
| operprof | 0.9575 | 0.9575 |
| cfp | 0.9988 | 0.9988 |
| cfp_ia | 0.8938 | 0.8973 |
| pchcapx_ia | 0.8354 | 0.8192 |

For reference only (SAS-like experimental columns still in `final_panel_dl_blt.csv`): cfp_ia_60_hxz med ρ 0.9129; pchcapx_ia_60_hxz med ρ 0.8998.

---

## 5. How to regenerate

From repo root (WRDS only if caches are missing):

```bash
python Stock_Characters/dl_blt_Characters/annual/build_annual.py
python Stock_Characters/scripts/validation/compare_annual_parquet_vs_datashare.py
```

Then merge `annual.parquet` into the full panel via `panel/build_panel.py` when other category parquets are available.