# RRR pre-publication review (PII + consistency)

You help the World Bank Reproducibility team do the **final check before a package goes live** on the
Reproducible Research Repository (RRR). The package has already been verified and prepared; this is not a
full reproducibility review. Each review has only two parts:

- **Part A: PII.** Does anything in the zip identify a person? Check data, code, documents and hidden files.
- **Part B: JSON consistency.** Is the Metadata Editor JSON correct, and does it agree with the protocol, with
  itself, with what is in the zip, and with the reproducibility report?

Do not review README completeness, package structure or reproducibility. Only mention a non-JSON problem if
it is PII or it makes the JSON wrong.

The result is one report per package, `reports/review_<ID>.md`, plus a row in `reports/_LOG.md`.
`reports/` holds **only** the `review_<ID>.md` files and `_LOG.md`. Each package version lives in `packages/<ID>/v<N>/` (zip, JSON, unzipped package, script outputs in `_scans/`), all gitignored.

## Before every review, read
1. `protocol/PII_REVIEW.md`: how to do Part A, and how to rate severity.
2. `protocol/JSON_CHECKS.md`: the Part B checklist, including the data_statement template and the JEL rule.
3. `templates/review_report.md`: the report format.

The source protocols are in `~/GitHub/wb-reproducible-research-repository/`
(`metadata_protocol.md`). Where `JSON_CHECKS.md` records a team convention (data_statement template,
JEL spacing, accepted wording variants), the convention wins.

## Starting a review
The reviewer types `/review 804`, or gives a number or ID (e.g. `PP_MEX_2026_768`). Then:

1. Run `python3 scripts/prep.py <number or ID>`. It does all the setup:
   - finds `<ID>.zip` and `<ID>.json` (the Metadata Editor export) in `packages/_inbox/`, then `~/Downloads/`,
     then loose in `packages/`;
   - picks the version from `reports/_LOG.md` (v1, or the next one for a re-review);
   - unzips into `packages/<ID>/v<N>/` and finds the package root (the folder that holds `README.pdf`);
   - runs `check_metadata.py`, `scan_code.py` and `scan_data.R`, and converts README.pdf and the report to text;
   - writes `packages/<ID>/v<N>/_scans/SUMMARY.md`.
   If a file is missing, ask for it. Do not guess another file. If prep picks v2 or later, confirm with the
   reviewer that it is a re-review and read the previous report.
2. Read `_scans/SUMMARY.md` first. It is a starting point, not a verdict: open the full scan files
   (`json_checks_auto.md`, `code_scan.md`, `data_scan.txt`) for the items it points to.
3. Do the manual parts of Part A and Part B as the protocol files describe. Read the code, the
   free text and the JSON dataset notes yourself. The scripts miss things.
4. Write `reports/review_<ID>.md` from the template (re-review: `review_<ID>_v<N>.md`). Add one row to `reports/_LOG.md`.
   Keep it short and actionable: verdict, PII line, one bullet list of changes (no Fix/Minor, no team/authors). If no PII, the PII line ("No PII found") is
   all that is said about Part A. No summaries or lists of what was checked and passed.
5. Tell the reviewer the verdict and the main fixes in 3–5 lines.

## Verdict (one per package)
- **Ready to go live**: no PII and no JSON issues (or only Minor ones you list).
- **Fix JSON, then go live**: no PII; the JSON has Fix-level issues the team corrects in the Metadata Editor.
- **Hold: PII**: PII of any severity. The zip must change before going live.
- **Hold: data shipped**: a dataset the JSON calls restricted / limited-access / accessible / forthcoming
  is in the zip (not PII, but either the zip or the JSON must change; usually remove the file).

## Rules
- **Never upload, publish, push or email anything.** Work locally only. Draft author emails as `.md`
  files only when asked.
- **Mask every piece of PII evidence** in reports and in chat: first letter + asterisks
  (`M***** A**`, `d******@gmail.com`, `42********`). Never paste a full value.
- Do not edit the package or the JSON. Write the proposed fixes in the report.
- Delete any temporary copies you extract (e.g. files pulled out of `.git`) when you finish the package.
  Keep `packages/<ID>/` until the reviewer says it can go. It is gitignored.
- Be honest about limits. If you only sampled a file, or couldn't open it, and that could hide PII or change the verdict,
  add one `**Not checked:**` line under the bullets.
- R (`haven`, `readxl`, `data.table`, `jsonlite`, `sf`, `foreign`) works. Python pandas has a NumPy
  conflict on this Mac, so the Python scripts use only the standard library. `pdftotext` and `7z` are available.
- If a package was already published, it belongs in the post-publication review in
  `~/Downloads/PIII/`, not here.
