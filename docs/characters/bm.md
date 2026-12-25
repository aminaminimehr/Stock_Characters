# bm

Current construction:

1. **Rolling expansion** — signal months are 7–20 months after `datadate` (fiscal-year-end-agnostic).
2. **Separate numerator/denominator timing** — `book_equity` is expanded from the fiscal year-end `datadate`; December ME is expanded from December 31. Monthly `bm = book_equity / December ME`.
3. **Book equity** — panel uses Fama-French / HXZ: `(seq, else ceq+pref, else at−lt) + txditc − preferred` (preferred subtracted once). Datashare uses `ceq + txditc − preferred`, which subtracts preferred twice whenever `seq − ceq ≈ preferred`. We keep the panel formula.
