---
description: Pre-publication review of one RRR package (PII + JSON consistency)
argument-hint: <package number or ID, e.g. 804 or PP_PAK_2026_804>
---

Review package `$ARGUMENTS` following CLAUDE.md.

1. Run `python3 scripts/prep.py $ARGUMENTS`. It finds the zip and JSON, picks the version from `reports/_LOG.md`,
   unzips into `packages/<ID>/v<N>/`, runs all three scanners and writes `_scans/SUMMARY.md`.
   - If it says the package is missing, ask the reviewer for the files. Do not guess another file.
   - If `_LOG.md` already has this ID (prep picks v2, v3…), confirm with the reviewer that this is a re-review,
     and read the previous `reports/review_<ID>*.md` so you can check whether its items were fixed.
2. Read `protocol/PII_REVIEW.md`, `protocol/JSON_CHECKS.md` and `templates/review_report.md`, then
   `_scans/SUMMARY.md`. Open the full scan files only for the items the summary points to.
3. Do the manual parts of Part A and Part B: read the README and report text, the JSON free-text fields and dataset
   notes, the code, and any free text or flagged variables in the data. The scripts are a starting point only.
4. Write `reports/review_<ID>.md` (`_v<N>.md` for re-reviews) and add one row to `reports/_LOG.md`.
5. Tell the reviewer the verdict and the main fixes in 3–5 lines.
