# Batch 0 — bm and bm_ia: specifications that caused the discrepancy

This note records the seven specifications that were causing the mismatch between our panel's `bm`/`bm_ia` and datashare's `bm`/`bm_ia`, and how each was resolved. The final correlations after all fixes: bm = 0.9715, bm_ia = 0.9356.

---

## Formulas

### `bm` — book-to-market

**Formula:**

```
bm = ceq / mve_f
```

**Elements:**
- `ceq` = Compustat common equity (total common equity, annual item `ceq`)
- `mve_f` = firm market equity in December (sum of CRSP price × shares outstanding per permco-year, exchcd 1–3, no shrcd filter), held constant for 12 months via June expansion

### `bm_ia` — industry-adjusted book-to-market

**Formula:**

```
bm_ia = bm - mean(bm)
```

grouped by `(sic2, signal_yyyymm)`.

**Elements:**
- `bm` = the book-to-market character above
- `mean(bm)` = the average `bm` across all firms in the same 2-digit SIC industry and signal month
- `sic2` = first 2 digits of historical SIC code (zero-padded 4-digit SIC string, `substr` style)
- `signal_yyyymm` = the monthly signal date (June-expanded from the fiscal year-end)

---

## The seven specifications that caused the discrepancy

### 1. December ME vs point-in-time monthly ME

- **Our panel (initially):** used the point-in-time monthly CRSP market equity as the denominator — `bm = book_equity / current_month_ME`.
- **Datashare:** uses **December ME** held constant for 12 months (June expansion).
- **Effect:** switching to December ME lifted bm from ~0.96 to 0.9692 and bm_ia to 0.9364.

### 2. Industry classification: SIC2 vs FFI49

- **Our panel (initially):** tried FFI49 industry classification for the `bm_ia` demean.
- **Datashare:** uses **SIC2** (first 2 digits of historical SIC code).
- **Effect:** FFI49 gave bm_ia correlation of only **0.2942**; SIC2 gave **0.9364**. This was the single biggest lever.

### 3. Industry-mean timing: full plateau vs shrinking/rotating set

- **Our panel (initially):** computed the industry mean over a shrinking/rotating set of firms.
- **Datashare:** takes the mean over **all June-expanded bm rows** by `(SIC2, signal_yyyymm)`.
- **Effect:** the shrinking-set version dropped bm_ia from 0.935 to **0.42** — far too noisy.

### 4. permco mapping (CCM lpermco vs CRSP-monthly mode)

- **Our panel (initially):** the cached CCM link table was pulled without `lpermco`, so permco was derived as the **mode permco per permno** from the CRSP monthly MSF cache. For ~1% of firms (single-permno where CRSP-monthly permco disagrees with CCM lpermco), this assigned the wrong permco, so the December-ME merge found the wrong permco's ME.
- **Datashare:** uses CCM `lpermco` directly.
- **Effect:** re-pulling CCM with `lpermco AS permco` restored bm_ia to 0.936.

### 5. shrcd filter on December ME

- **Our panel (initially):** December ME was computed from a monthly CRSP cache pulled with `shrcd IN (10,11)`.
- **Datashare:** uses `exchcd IN (1,2,3)` only, **no shrcd filter**. For multi-permno permcos, the shrcd filter drops some permnos from the permco December-ME sum, shifting bm.
- **Effect:** pulling a dedicated shrcd-free December ME (`exchcd 1-3` only) fixed this.

### 6. shrcd filter on the active universe

- **Our panel (initially):** the active CRSP monthly universe (used to drop delisted firm-months) was built from the same shrcd-10/11 cache. Datashare uses the broader **exchcd-1-3** universe with no shrcd filter.
- **Effect:** the shrcd filter dropped ~800 firms/month that datashare keeps (share codes 12, 15, etc. — ADRs, REITs, foreigners). Pulling a dedicated exchcd-1-3 active universe closed this gap.

### 7. `be > 0` and `bm > 0` filters (negative/zero book equity)

- **Our panel (initially):** filtered `book_equity > 0` and `bm > 0`.
- **Datashare:** does **NOT** filter — it keeps negative and zero bm (3.41% of bm rows, min bm = -4.75; 103,699 non-positive rows). Green's SAS code has `bm = ceq/mve_f` with no sign filter (only a non-missing filter at line 1149).
- **Effect:** dropping both filters shrank datashare-only from 265 to 65 (Jan 2021) and from 235 to 94 (Jan 2015); bm correlation rose to 0.9715 and bm_ia held at 0.9356.

---

## Summary table

| # | Specification | Our panel (before) | Datashare | Effect on correlation |
|---|--------------|-------------------|-----------|----------------------|
| 1 | ME denominator | Point-in-time monthly ME | December ME (held 12 mo) | bm 0.96 → 0.969; bm_ia → 0.936 |
| 2 | Industry classification | FFI49 | SIC2 | bm_ia 0.29 → 0.94 |
| 3 | Industry-mean timing | Shrinking/rotating set | Full June plateau | bm_ia 0.42 → 0.94 |
| 4 | permco source | CRSP-monthly mode | CCM lpermco | bm_ia restored to 0.936 |
| 5 | shrcd on December ME | shrcd ∈ (10,11) | No shrcd filter | Shifted bm for multi-permno permcos |
| 6 | shrcd on active universe | shrcd ∈ (10,11) | No shrcd filter | ~800 firms/month dropped |
| 7 | Sign filters | `be > 0` and `bm > 0` | No sign filter | 3.4% of rows restored; bm → 0.9715 |

The biggest single levers were **#2 (SIC2 vs FFI49)** and **#3 (full plateau vs shrinking set)** — together they moved bm_ia from 0.29 to 0.94. The sign filter (#7) was the last fix and accounted for the final bump from 0.9709 to 0.9715 on bm, plus a meaningful availability improvement (the 103,699 non-positive-bm rows that we had been dropping entirely).
