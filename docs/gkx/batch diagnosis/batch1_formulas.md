# Batch 1 — SAS lag bug characters: formulas

This note gives the simple formula for each character in Batch 1 (the SAS `lag()` bug group). All five characters share the same root cause — SAS's `lag()` function pulls the previous row's value regardless of firm — but propagate it differently. See `sas_lag_bug_report.md` in the parent folder for the full propagation analysis.

---

## 1. `cfp` — cash flow to price

**Formula:**

```
cfp = oancf / mve_f
```

When `oancf` is missing (pre-1988), the fallback is:

```
cfp = (ib - ((act - lag(act) - (che - lag(che))) - ((lct - lag(lct)) - (dlc - lag(dlc)) - (txp - lag(txp)) - dp))) / mve_f
```

**Elements:**
- `oancf` = operating cash flow (Compustat annual, `oancf`)
- `mve_f` = firm market equity (December, from CRSP)
- `ib` = income before extraordinary items (`ib`)
- `act` = current assets (`act`)
- `che` = cash and short-term investments (`che`)
- `lct` = current liabilities (`lct`)
- `dlc` = debt in current liabilities (`dlc`)
- `txp` = income taxes payable (`txp`)
- `dp` = depreciation and amortization (`dp`)
- `lag(x)` = previous row's value of `x` (SAS queue — crosses firm boundary at `count=1`)

**The bug:** At a firm's first Compustat year (`count=1`), all `lag()` terms return the **previous firm's** values, producing a spurious non-missing `cfp`. `cfp` is not in the `req` cleanup array, so the spurious value survives.

---

## 2. `cfp_ia` — industry-adjusted cash flow to price

**Formula:**

```
cfp_ia = cfp - mean(cfp)
```

grouped by `(sic2, fyear)`.

**Elements:**
- `cfp` = the cash-flow-to-price character above (including the spurious first-year values)
- `mean(cfp)` = the average `cfp` across all firms in the same 2-digit SIC industry and fiscal year
- `sic2` = first 2 digits of historical SIC code
- `fyear` = fiscal year

**The bug:** The spurious first-year `cfp` values enter the industry mean, so the contaminated mean is subtracted from **every** firm in that industry-year — not just the first-year firms. This is why `cfp_ia` has low correlation even though `cfp` itself matches well on non-first-year rows.

---

## 3. `cashdebt` — cash flow to debt

**Formula:**

```
cashdebt = (ib + dp) / ((lt + lag(lt)) / 2)
```

**Elements:**
- `ib` = income before extraordinary items (`ib`)
- `dp` = depreciation and amortization (`dp`)
- `lt` = total liabilities (`lt`)
- `lag(lt)` = previous row's total liabilities (SAS queue — crosses firm boundary at `count=1`)

**The bug:** At `count=1`, `lag(lt)` returns the previous firm's `lt`, so the denominator becomes `(this_firm_lt + previous_firm_lt) / 2` instead of missing. `cashdebt` is not in the `req` array, so the spurious value survives. There is **no** industry-adjusted version of `cashdebt` in the 94, so the bug stays self-contained.

---

## 4. `pchcapx_ia` — industry-adjusted percentage change in capital expenditure

**Formula:**

First, `capx` is imputed when missing:

```
if capx is missing and count >= 2:
    capx = ppent - lag(ppent)
```

Then:

```
pchcapx = (capx - lag(capx)) / lag(capx)
```

Then:

```
pchcapx_ia = pchcapx - mean(pchcapx)
```

grouped by `(sic2, fyear)`.

**Elements:**
- `capx` = capital expenditure (`capx`)
- `ppent` = net property, plant and equipment (`ppent`)
- `lag(ppent)` = previous row's PPENT (SAS queue — desynchronizes because it only advances when `capx` is missing)
- `lag(capx)` = previous row's capx
- `pchcapx` = percentage change in capx
- `mean(pchcapx)` = industry-year average of `pchcapx`
- `sic2` = first 2 digits of historical SIC code
- `fyear` = fiscal year

**The bug:** The `lag(ppent)` is inside an `if missing(capx)` block. In SAS, `lag()` only pushes to its queue when the line executes, so the queue desynchronizes across firms — `lag(ppent)` can return a value from a different firm several rows back. This produces a **wrong (but non-missing)** imputed `capx`, which flows into `pchcapx`, which contaminates the industry mean, which shifts `pchcapx_ia` for every firm in the industry-year. Both panels impute `capx`, so there is no availability gap — the problem is entirely in the values.

---

## 5. `grcapx` — growth in capital expenditure

**Formula:**

```
grcapx = (capx - lag2(capx)) / lag2(capx)
```

**Elements:**
- `capx` = capital expenditure (`capx`, possibly imputed as `ppent - lag(ppent)` — see `pchcapx_ia` above)
- `lag2(capx)` = the value of `capx` from two rows prior (SAS queue)

**The bug:** Inherits the same imputed-`capx` contamination from the `lag(ppent)` desynchronization. However, `grcapx` is protected by a `count < 3` guard (nulled at first and second firm year), and has **no** industry-adjusted version in the 94, so the error stays localized to firms with missing `capx`. Impact is minimal.
