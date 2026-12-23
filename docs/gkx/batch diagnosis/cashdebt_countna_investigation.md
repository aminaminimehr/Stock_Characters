# cashdebt count=NA investigation — fiscal-year-end timing misalignment

This report investigates the `count=NA` bucket from the cashdebt gap decomposition: datashare-only keys where the permno links to a gvkey via CCM, but the datashare month does not fall in any funda row's 12-month signal expansion window.

**The finding: there IS a fiscal-year-end timing misalignment between our panel and datashare.** It affects non-December fiscal year-end firms, and it has implications for the replication study.

**Diagnostic script:** `scripts/validation/diag_cashdebt_countna.py`

---

## Executive summary

1. **98.6% of the count=NA bucket consists of non-December fiscal year-end firms.** Our panel's 12-month expansion assumes December fiscal year-ends (July of fyear+1 to June of fyear+2). For non-December fiscal year-ends, this expansion window is misaligned with datashare's signal months.

2. **Datashare uses a rolling join, not a fixed expansion.** Green's SAS code (line 768) aligns annual data to return months using a 5–10 month rolling lag from the return month to the datadate. Our panel uses a fixed July(fyear+1)–June(fyear+2) expansion. These two approaches produce different signal months for non-December fiscal year-end firms.

3. **The month difference is consistently negative (-6 to -1 months).** Datashare assigns signals to EARLIER months than our panel for non-December fiscal year-end firms. This means datashare makes annual data available sooner after the fiscal year-end than our panel does.

4. **95.8% of count=NA keys have nearest funda count=2.** These are established firms (not first-year), so the gap is NOT from the lag bug — it's purely a timing/alignment issue.

---

## 1. How the decomposition table was constructed

The original `cashdebt_gap_diagnosis.md` decomposition was built as follows:

1. **Load datashare cashdebt keys**: (permno, month) pairs where datashare has non-null cashdebt
2. **Load our panel cashdebt keys**: (permno, signal_yyyymm) pairs from `annual.parquet` where cashdebt is non-null
3. **Compute ds_only**: datashare keys NOT in our panel (left-anti join)
4. **Attach gvkey via CCM**: for each ds_only key, find the gvkey using the CCM link table (permno → gvkey where the datashare month falls within [linkdt, linkenddt])
5. **Attach count via funda**: for each (gvkey, datashare_month), look up the firm's Compustat year index (`count` = cumcount+1 per gvkey) by matching the datashare month to the 12-month expansion window (July of fyear+1 to June of fyear+2)
6. **Classify**:
   - **count=1**: the datashare month falls in the first funda row's expansion window → lag bug
   - **count=2, count>=3**: the datashare month falls in a later funda row's expansion window
   - **count=NA**: gvkey found via CCM, but the datashare month does NOT fall in ANY funda row's expansion window
   - **no gvkey match**: permno not in our CCM link table at all

The **count=NA** bucket (70,249 in the original diagnostic, 40,750 in the refined investigation*) is the focus of this report.

*The count differs between the two scripts because the original used a simplified signal_yyyymm=month mapping, while the refined script uses the full 12-month expansion. The refined number (40,750) is more accurate.

---

## 2. The count=NA bucket is almost entirely non-December fiscal year-ends

| Metric | Count | % of count=NA |
|--------|------:|--------------:|
| Total count=NA keys | 40,658 | 100% |
| Non-December nearest datadate | 40,087 | **98.6%** |
| December nearest datadate | 571 | 1.4% |

**This is the key finding.** The count=NA bucket is not random noise — it's almost entirely composed of firms with non-December fiscal year-ends.

### Nearest funda datadate month distribution (count=NA keys)

| Month | Count | Note |
|------:|------:|------|
| 1 (Jan) | 5,766 | |
| 2 (Feb) | 2,496 | |
| 3 (Mar) | 9,702 | Largest non-December bucket |
| 4 (Apr) | 2,653 | |
| 5 (May) | 2,302 | |
| 6 (Jun) | 9,300 | Second largest non-December bucket |
| 7 (Jul) | 1,783 | |
| 8 (Aug) | 1,385 | |
| 9 (Sep) | 3,635 | Third largest non-December bucket |
| 10 (Oct) | 791 | |
| 11 (Nov) | 274 | |
| 12 (Dec) | 571 | Only 1.4% |

### All funda datadate month distribution (for comparison)

| Month | Count | % of total |
|------:|------:|----------:|
| 12 (Dec) | 264,295 | 65.9% |
| 3 (Mar) | 21,361 | 5.3% |
| 6 (Jun) | 28,662 | 7.1% |
| 9 (Sep) | 23,771 | 5.9% |
| Other | 63,318 | 15.8% |

December fiscal year-ends dominate Compustat (65.9%), but the count=NA bucket is almost entirely non-December (98.6%). This means our expansion logic fails disproportionately for the ~34% of firms with non-December fiscal year-ends.

---

## 3. The month difference is consistently negative — datashare is earlier

For each count=NA key, we found the nearest funda datadate and computed `month_diff = datashare_month - nearest_datadate_month`:

| month_diff range | Count | Interpretation |
|------------------|------:|----------------|
| [-100, -24) | 12 | Datashare is >2 years before datadate (edge case) |
| [-24, -18) | 0 | |
| [-18, -12) | 12 | |
| [-12, -6) | 202 | Datashare is 6-12 months before datadate |
| **[-6, -1)** | **23,017** | **Datashare is 1-6 months before datadate (dominant)** |
| [-1, +1) | 8,262 | Datashare ≈ datadate month |
| [+1, +6) | 7,797 | Datashare is 1-6 months after datadate |
| [+6, +12) | 1,032 | |
| [+12, +18) | 239 | |
| [+18, +24) | 24 | |
| [+24, +100) | 18 | |

**The dominant bucket is month_diff = -6 to -1 (23,017 keys, 56.6%).** This means datashare's signal month is 1-6 months BEFORE the nearest funda datadate. Since our expansion starts at July of (datadate.year + 1) — which is 7+ months after a December datadate and even more for non-December datadates — datashare is making the data available earlier than our panel.

### December datadates only (571 keys)

| Position | Count |
|----------|------:|
| month_diff < 7 (BEFORE our expansion window) | 547 |
| month_diff 7-18 (WITHIN our expansion window) | **0** |
| month_diff > 18 (AFTER our expansion window) | 24 |

**Zero keys fall within our expansion window** — this confirms the expansion logic is correct for December fiscal year-ends (these 571 keys are edge cases where the nearest datadate is December but the datashare month is outside the 12-month window, likely due to the firm having a non-December fiscal year-end in a different year).

---

## 4. The nearest funda count is overwhelmingly count=2

| Nearest count | Number of count=NA keys | % |
|--------------:|------------------------:|---:|
| 1 | 1,655 | 4.1% |
| **2** | **38,953** | **95.8%** |
| 3 | 9 | 0.0% |
| 4 | 4 | 0.0% |
| 6+ | 37 | 0.1% |

**95.8% of count=NA keys have nearest funda count=2.** This means these are established firms in their second Compustat year — NOT first-year firms affected by the lag bug. The gap is purely a timing/alignment issue, not a formula bug.

---

## 5. Root cause: our fixed July-June expansion vs datashare's rolling join

### Our panel's approach (build_annual.py)

Each annual funda row is expanded into 12 monthly signal rows: **July of (fyear+1) to June of (fyear+2)**, where `fyear = datadate.year`. This is a fixed 12-month expansion that assumes:
- All firms have December fiscal year-ends (so fyear = the calendar year of the datadate)
- The signal starts 7 months after the fiscal year-end (July) and lasts 12 months

For non-December fiscal year-ends, this breaks:
- A firm with datadate = March 2020 has `fyear = 2020`
- Our expansion: July 2021 to June 2022 (15-27 months after the fiscal year-end)
- This is too late — the data should be available sooner

### Green's SAS code approach (line 768)

```768:768:Stock_Characters/Supplementary_assistive_files/SAS_codes/Greens_code.sas
     intnx('MONTH',a.date,-10)<=b.datadate<=intnx('MONTH',a.date,-5,'beg');
```

This is a **rolling join**: for each CRSP return month `a.date`, find the most recent Compustat annual datadate `b.datadate` that is 5-10 months old. This is fiscal-year-end-agnostic — it uses the actual datadate, not the calendar year.

For a March 2020 fiscal year-end:
- The data becomes available for return months where: a.date - 10 months <= March 2020 <= a.date - 5 months
- This means: a.date >= August 2020 (5 months after March) and a.date <= January 2021 (10 months after March)
- So the signal runs from August 2020 to January 2021

Our panel, by contrast, would expand this to July 2021 - June 2022 — **11-17 months later** than datashare.

### The implication

For non-December fiscal year-end firms:
- **Datashare assigns the signal to months 5-10 after the fiscal year-end** (rolling join)
- **Our panel assigns the signal to months 7-18 after the calendar year of the fiscal year-end** (fixed expansion)

For December fiscal year-ends, these roughly coincide (both start around July of the next year). For non-December fiscal year-ends, they diverge significantly.

---

## 6. Implications for the replication study

This timing misalignment has several implications:

### 6.1 It affects ~34% of Compustat firms
Non-December fiscal year-ends account for ~34% of Compustat funda rows. For these firms, our panel assigns annual character values to the wrong months — typically 6-12 months too late.

### 6.2 It inflates the datashare-only gap for ALL annual characters
This is not specific to cashdebt. Every annual character (bm, cfp, acc, etc.) uses the same July-June expansion in our panel. The count=NA timing gap affects all of them equally. The 40,750 count=NA keys for cashdebt are likely the same 40,750 keys that would appear as count=NA for bm, cfp, acc, etc.

### 6.3 It may affect cross-sectional correlations
If our panel assigns a firm's annual data to months 7-18 after the calendar year, but datashare assigns it to months 5-10 after the fiscal year-end, then in any given month, our panel may use a different fiscal year's data than datashare for non-December firms. This would reduce the cross-sectional correlation for all annual characters, especially for firms with non-December fiscal year-ends.

### 6.4 It explains part of the "count=NA" mystery
The original decomposition attributed 70,249 count=NA keys (28.9% of the ds_only gap) to "signal-month misalignment." We now know this is specifically a **non-December fiscal year-end expansion mismatch**, not a random alignment issue.

### 6.5 The fix would be to use a rolling join
To match datashare, our panel should replace the fixed July-June expansion with a rolling join that maps each return month to the most recent annual datadate that is 5-10 months old. This would:
- Align non-December fiscal year-end firms with datashare
- Remove the 40,750 count=NA keys from the ds_only gap
- Potentially improve cross-sectional correlations for all annual characters

---

## 7. Summary

| Question | Answer |
|----------|--------|
| What is count=NA? | Datashare-only keys where gvkey is found but the datashare month doesn't fall in our 12-month expansion window |
| How big is it? | 40,750 keys (refined) / 70,249 keys (original diagnostic) |
| What causes it? | Our fixed July(fyear+1)-June(fyear+2) expansion vs datashare's rolling 5-10 month lag join |
| Is it fiscal-year-end timing? | **Yes — 98.6% of count=NA keys have non-December fiscal year-ends** |
| Is it the lag bug? | **No — 95.8% have nearest count=2 (established firms, not first-year)** |
| Does it affect other characters? | **Yes — every annual character uses the same expansion logic** |
| Can it be fixed? | Yes — replace the fixed expansion with a rolling join matching Green's SAS line 768 |

The count=NA bucket is a **systematic fiscal-year-end timing misalignment**, not random noise. It affects all annual characters, not just cashdebt, and it represents a real difference between our panel's construction and datashare's construction that goes beyond the SAS lag bugs documented in Batch 1.
