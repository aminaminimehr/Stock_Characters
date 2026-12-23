# SAS `lag()` bugs — impact on the 94 datashare characters

This report documents the characters in datashare's 94-column panel whose construction in Green's original SAS code ([`Greens_code.sas`](../../Supplementary_assistive_files/SAS_codes/Greens_code.sas), copied verbatim into [`Related_to_Dachengs_EAPVML_paper.sas`](../../Supplementary_assistive_files/SAS_codes/Related_to_Dachengs_EAPVML_paper.sas)) contains a class of bugs rooted in SAS's `lag()` function. The bugs all share the same root cause but propagate into the final panel in different ways — some hurt availability, some hurt correlation, and some do both.

---

## 1. The root cause: SAS `lag()` is a queue, not a per-firm shift

In pandas, `groupby("gvkey").shift(1)` shifts within each firm. In SAS, `lag(x)` pushes `x` into a **single hidden queue** and returns the previously-pushed value — **regardless of which firm that value came from**. At the first row of a new firm (`count=1`), `lag(x)` returns the **previous firm's last-row** value.

Green's code uses a per-firm counter (`count`) and a cleanup array (`req`) that nulls lag-dependent variables at `count=1`:

```228:238:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
						array req{*} chadv agr invest gma chcsho lgr egr chpm chinv hire cf acc pctacc absacc spi sgr
									pchsale_pchinvt pchsale_pchrect pchgm_pchsale pchsale_pchxsga pchcapx ps roa cfroa xrdint capxint xadint divi divo
									obklg chobklg grltnoa chdrc rd pchdepr grGW pchcurrat pchquick pchsaleinv roe operprof;
						if count=1 then do;
							do b=1 to dim(req);
							req(b)=.;
							end;
						end;
```

This catches most lag-dependent characters. But a few were **left off the list**, and one bug cannot be caught by this mechanism at all.

## 2. The two bug types

| Type | Mechanism | When it fires | What it produces |
|------|-----------|---------------|------------------|
| **A — Missing from `req`** | Character uses `lag()` at `count=1` but is not in the `req` array | First Compustat year per firm | A **spurious non-missing value** built from the previous firm's data |
| **B — Conditional `lag()` desync** | `lag()` is inside an `if` block, so the queue only advances on some rows | `count≥2` when `capx` is missing | A **wrong (but non-missing) value** built from a desynchronized queue |

**Key difference:** Type A creates values from nothing (our correct panel has missing → availability gap). Type B creates wrong values where both panels have something (no availability gap, but value disagreement).

---

## 3. Affected characters in datashare's 94

Five characters in the 94 are affected. Three have Type A; two have Type B (via imputed `capx`).

### 3.1 `cfp` — Type A (availability gap)

**Formula** (Green line 144, Dacheng line 368):

```144:145:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
						cfp=(ib-(	(act-lag(act) - (che-lag(che))) - (  (lct-lag(lct))-(dlc-lag(dlc))-(txp-lag(txp))-dp ) ))/mve_f;
							if not missing(oancf) then cfp=oancf/mve_f;
```

- Uses `lag(act)`, `lag(che)`, `lag(lct)`, `lag(dlc)`, `lag(txp)` — all cross-firm at `count=1`.
- **Not in `req`** (only `za_cfp` is).
- Line 145 overrides with `oancf/mve_f` when `oancf` exists. Before ~1988, `oancf` is missing, so the fallback formula at line 144 fires — producing a spurious `cfp` from the previous firm's balance sheet.

**Propagation:** At `count=1` before ~1988, datashare has a spurious non-missing `cfp`; our panel correctly has missing. This creates a **datashare-only availability gap** (~385 firms/month in 1980–89). On matched rows both panels use `oancf/mve_f`, so values agree almost perfectly.

**Measured impact:**
- Median Spearman on matched rows: **0.999** (very high — the bug is invisible here because matched rows use the same formula)
- Availability: 86,215 datashare-only keys (rows datashare has that we correctly don't)

---

### 3.2 `cfp_ia` — Type A + industry-mean amplification (low correlation)

**Formula** (Green line 247, Dacheng line 546):

```247:247:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
							cfp-mean(cfp) as cfp_ia
```

`cfp_ia = cfp - mean(cfp)` grouped by `(sic2, fyear)`.

- Inherits the `cfp` bug: the spurious first-year `cfp` values enter the industry mean.
- The contaminated mean is subtracted from **every firm in that industry-year**, not just the first-year firms.

**Propagation:** The Type A availability gap (spurious `cfp` values) contaminates the industry mean, which shifts `cfp_ia` for all firms in the industry. So even firms with correct `cfp` get a wrong `cfp_ia`.

**Measured impact:**
- Median Spearman: **0.894** (low)
- Exact match on matched rows: **2.9%** (the industry-mean shift moves almost every value)
- Availability: similar gap to `cfp`

This is the clearest example of the full propagation chain: **Type A bug → spurious values → industry-mean contamination → low correlation on all rows**.

---

### 3.3 `cashdebt` — Type A (availability gap, no amplification)

**Formula** (Green line 189, Dacheng line 431):

```189:189:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
						cashdebt=(ib+dp)/((lt+lag(lt))/2);
```

- Uses `lag(lt)` — cross-firm at `count=1`.
- **Not in `req`** (only `za_cashdebt` is).
- At `count=1`, the denominator becomes `(this_firm_lt + previous_firm_lt)/2` instead of missing.

**Propagation:** Same as `cfp` — spurious non-missing value at `count=1`. But `cashdebt` has **no industry-adjusted version** in the 94, so the bug is self-contained: only the first-year firm's own `cashdebt` is wrong. It does not spread to other firms.

**Measured impact:**
- Median Spearman on matched rows: **0.998** (very high)
- Exact match: **97.9%**
- Availability: 241,878 datashare-only keys (8.2% of datashare's total — larger than `cfp`'s gap because `lt` is almost always present, so the fallback always fires)

The bug is invisible in the correlation because matched rows agree. It only shows up as a datashare-only availability gap.

---

### 3.4 `pchcapx_ia` — Type B + industry-mean amplification (low correlation, no availability gap)

**Formula** — `capx` imputation (Green line 168, Dacheng line 410):

```168:168:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
							if missing(capx) and count>=2 then capx=ppent-lag(ppent);
```

Then `pchcapx` (Green line 169):

```169:169:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
						pchcapx=(capx-lag(capx))/lag(capx);
```

Then `pchcapx_ia` (Green line 246):

```246:246:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
						pchcapx-mean(pchcapx) as pchcapx_ia
```

- The `lag(ppent)` at line 168 is inside an `if missing(capx)` block. In SAS, `lag()` only pushes to its queue **when the line executes**. So if `capx` is present for some firms and missing for others, the `ppent` queue gets out of sync — `lag(ppent)` can return a value from a different firm several rows back.
- `pchcapx` is in `req` (nulled at `count=1`), so the `count=1` case is handled. The bug fires at `count≥2` when `capx` is missing.
- **Our panel also imputes `capx`** (as `ppent - lag_ppent` with correct own-firm lag), so both panels produce a non-missing `pchcapx` for these firms. The difference is in the **value**, not the presence.

**Propagation:** The wrong imputed `capx` → wrong `pchcapx` for the affected firms → contaminated industry mean → wrong `pchcapx_ia` for **every firm in the industry-year**. No availability gap because both panels impute.

**Measured impact:**
- Median Spearman: **0.835** (low)
- Exact match on matched rows: **2.9%** (97% of matched values disagree — the industry-mean shift moves almost everything)
- Availability: near-perfect match (ds_only ≈ 67–87 firms/month in 1990s — tiny)

This is the opposite pattern from `cfp`: the availability plot looks great, but the correlation is low because the bug produces **wrong values** (not missing ones), and the industry mean amplifies them.

---

### 3.5 `grcapx` — Type B (minimal impact, no amplification)

**Formula** (Green line 170, Dacheng line 412):

```170:170:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
						grcapx=(capx-lag2(capx))/lag2(capx);
```

- Uses `lag2(capx)`, protected by `count<3` (Green lines 239–241), so `count=1,2` are nulled.
- Inherits the imputed-`capx` bug from line 168 (same desynchronized `lag(ppent)`).
- **No industry-adjusted version** in the 94, so no amplification.

**Propagation:** Only the firms with missing `capx` (a small fraction) get a wrong `grcapx`. The error does not spread to other firms.

**Measured impact:**
- Median Spearman: **0.991** (high)
- Exact match: **97.5%**

The bug exists but is barely visible because (a) only a small fraction of firms have missing `capx`, and (b) without an industry-adjusted version, the error stays localized to those firms.

---

## 4. Summary table

| Character | Bug type | SAS line (Green) | In `req`? | Has IA version? | Availability gap? | Correlation impact | Exact match |
|-----------|----------|-----------------:|:---------:|:---------------:|:-----------------:|:------------------:|------------:|
| `cfp` | A — cross-firm lag | 144 | ❌ | ✅ `cfp_ia` | **Yes** (ds_only) | None on matched rows | 97.7% |
| `cfp_ia` | A + IA amplification | 247 | — | — | Yes (inherited) | **Low** (0.894) | 2.9% |
| `cashdebt` | A — cross-firm lag | 189 | ❌ | ❌ | **Yes** (ds_only) | None on matched rows | 97.9% |
| `pchcapx_ia` | B — lag desync + IA | 168, 246 | — | — | No (both impute) | **Low** (0.835) | 2.9% |
| `grcapx` | B — lag desync | 170 | count<3 guard | ❌ | No | Minimal (0.991) | 97.5% |

## 5. Why the same root cause produces different symptoms

The two bug types interact with industry averaging differently:

```
Type A (missing from req):
  count=1 → spurious non-missing value from previous firm
  → our panel correctly has missing
  → AVAILABILITY GAP (datashare_only)
  → if IA version exists: spurious values contaminate industry mean
    → LOW CORRELATION on all rows (cfp_ia)

Type B (conditional lag desync):
  count≥2, capx missing → wrong non-missing value from desynced queue
  → our panel also imputes (correctly) → both non-missing
  → NO AVAILABILITY GAP
  → if IA version exists: wrong values contaminate industry mean
    → LOW CORRELATION on all rows (pchcapx_ia)
  → if no IA version: error stays localized → minimal impact (grcapx)
```

The industry-mean subtraction (`x - mean(x)` by `(sic2, fyear)`) is the amplifier. A bug that affects even a few firms shifts the mean, which shifts the IA value for **every** firm in that industry-year. This is why `cfp_ia` and `pchcapx_ia` have exact-match rates near 3% despite their base characters matching at 97%+.

## 6. Our decision

We do **not** replicate either bug. Our builder uses correct own-firm lags (`groupby("gvkey").shift(1)`) and correct imputation (`ppent - lag_ppent` with own-firm lag). The cost is a small correlation loss on `cfp_ia` (0.894 vs 0.913 for the SAS-mimicking variant) and `pchcapx_ia` (0.835 vs 0.900). We accept this to avoid injecting cross-firm contamination into the panel. The remaining gaps are a datashare-side data quality issue, not a formula mismatch on our side.
