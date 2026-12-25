# bm

Current construction:

1. **Rolling expansion** — signal months are 7–20 months after `datadate` (fiscal-year-end-agnostic).
2. **Separate numerator/denominator timing** — `book_equity` is expanded from the fiscal year-end `datadate`; December ME is expanded from December 31. Monthly `bm = book_equity / December ME`.
3. **Book equity (TEMP datashare-match)** — currently `ceq + txditc − preferred`, same as datashare. The economic FF/HXZ formula is `(seq, else ceq+pref, else at−lt) + txditc − preferred`. Revert after the match check.
