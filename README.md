# rrr-prepublication-review

## About this protocol

This repository holds the protocol the World Bank Reproducibility team uses for the final pre-publication
check of every package before it goes live on the Reproducible Research Repository (RRR). The check has two
parts: a review for personally identifiable information (PII) in the data, code, documents and hidden files,
and a consistency check of the package's metadata.

This is a work in progress. We are still refining the protocol and the scripts as we review more packages.
Feedback and suggestions are welcome: please open an issue or contact the team.

Claude-assisted **final check before a package goes live** on the
[Reproducible Research Repository](https://reproducibility.worldbank.org/). Two parts only:

- **Part A: PII.** Data, code, documents and hidden files (`.git`, logs, nested zips) are checked for anything that identifies a person.
- **Part B: JSON consistency.** The Metadata Editor JSON is checked against the
  [metadata protocol](../wb-reproducible-research-repository/metadata_protocol.md) and team conventions, against itself
  (data statement vs access types vs tags), against the zip contents, and against the reproducibility report.

## How to use
0. Just the first time you use the repo, create a folder named `packages` at the top level. 
1. Put `<ID>.zip` and the Metadata Editor export `<ID>.json` in the repo in the `packages/` folder.
2. Open Claude Code in this folder and type **`/review 768`** (the number is enough).
3. Claude runs `scripts/prep.py`, which sets up `packages/<ID>/v<N>/` and runs every scanner, then does the
   manual checks and writes `reports/review_<ID>.md`. It also adds a row to `reports/_LOG.md`.

## What's here
| path | what |
|---|---|
| `CLAUDE.md` | Workflow and rules Claude follows |
| `protocol/PII_REVIEW.md` | Part A steps and severity scale |
| `protocol/JSON_CHECKS.md` | Part B checklist (J1 fields, J2 datasets + data statement, J3 vs zip, J4 vs report) |
| `templates/review_report.md` | Report format |
| `.claude/commands/review.md` | The `/review <number>` command |
| `scripts/prep.py` | Setup + all scanners in one go; writes `_scans/SUMMARY.md` |
| `scripts/check_metadata.py` | Automated Part B checks (Python standard library) |
| `scripts/scan_data.R` | Automated PII scan of every data file (haven/readxl/data.table) |
| `scripts/scan_code.py` | Automated PII scan of code, logs, notebooks, `.git` history |
| `packages/_inbox/` | Optional drop folder for `<ID>.zip` + `<ID>.json` |
| `packages/<ID>/v<N>/` | One folder per version: zip, JSON, unzipped package, `_scans/` (gitignored, never committed) |
| `reports/` | Only `review_<ID>.md` (one per package, evidence masked) and `_LOG.md` |

Run the setup by hand (no Claude):
```bash
python3 scripts/prep.py 768            # or the full ID; --version N, --force, --skip-data
```

The scripts are a first pass only. Every FAIL/WARN is confirmed by hand, and free text, PDFs and the README are read
by a person (or by Claude) before the verdict is given.
