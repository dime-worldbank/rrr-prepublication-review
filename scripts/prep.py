#!/usr/bin/env python3
"""Set up a package for review and run every automated check (CLAUDE.md steps 1-4) in one go.

Usage:
    python3 scripts/prep.py 804                 # number or full ID (PP_PAK_2026_804)
    python3 scripts/prep.py 804 --version 2     # force the version (default: next one after _LOG.md)
    python3 scripts/prep.py 804 --force         # redo an existing packages/<ID>/v<N>/

Looks for <ID>.zip and <ID>.json in packages/_inbox/, then ~/Downloads/, then loose in packages/.
Files from _inbox/ or loose in packages/ are moved; files from ~/Downloads are copied.

Creates packages/<ID>/v<N>/ with the zip, the JSON, the unzipped package and _scans/, runs
check_metadata.py, scan_data.R and scan_code.py, converts README.pdf and the reproducibility report to
text, and writes _scans/SUMMARY.md: the one file to read first. Standard library only.
"""
import argparse, collections, glob, os, re, shutil, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKGS = os.path.join(REPO, "packages")
INBOX = os.path.join(PKGS, "_inbox")
DOWNLOADS = os.path.expanduser("~/Downloads")
LOG = os.path.join(REPO, "reports", "_LOG.md")
ID_RE = re.compile(r"^(RR|PP|FR)_[A-Z]{3}_20\d{2}_\d+$")
DATA_EXT = {".dta", ".sav", ".por", ".sas7bdat", ".csv", ".tsv", ".xlsx", ".xls", ".xlsm", ".rds", ".rdata", ".rda",
            ".parquet", ".feather", ".dbf", ".shp", ".gpkg", ".geojson", ".kml", ".json", ".qs", ".qs2", ".mat", ".h5"}
CODE_EXT = {".do", ".ado", ".r", ".rmd", ".qmd", ".py", ".ipynb", ".jl", ".m", ".sas", ".sps", ".sh"}
SKIP = re.compile(r"(^|/)(ado|adofiles|adopath|renv|site-packages|node_modules|\.git|__MACOSX)(/|$)")


def die(msg):
    sys.exit(f"prep.py: {msg}")


def rel(p):
    return os.path.relpath(p, REPO)


def find_inputs(key):
    """Return (ID, zip path or None, json path or None, source dir)."""
    if ID_RE.match(key):
        pat = key
    elif key.isdigit():
        pat = f"*_{key}"
    else:
        die(f"'{key}' is neither a package number nor an ID like PP_PAK_2026_804")
    for src in (INBOX, DOWNLOADS, PKGS):
        hits = sorted(glob.glob(os.path.join(src, pat + ".zip")) + glob.glob(os.path.join(src, pat + ".json")))
        ids = {os.path.splitext(os.path.basename(h))[0] for h in hits}
        ids = {i for i in ids if ID_RE.match(i)}
        if len(ids) > 1:
            die(f"more than one package matches '{key}' in {src}: {sorted(ids)}. Pass the full ID.")
        if ids:
            pid = ids.pop()
            z, j = os.path.join(src, pid + ".zip"), os.path.join(src, pid + ".json")
            return pid, (z if os.path.exists(z) else None), (j if os.path.exists(j) else None), src
    # already set up: packages/<ID>/v<N>/ (latest version), for --force re-runs
    done = sorted(glob.glob(os.path.join(PKGS, pat, "v*", pat + ".zip")) + glob.glob(os.path.join(PKGS, pat, "v*", pat + ".json")),
                  key=lambda p: int(re.search(r"/v(\d+)/", p).group(1)))
    if done:
        src = os.path.dirname(done[-1])
        pid = os.path.basename(os.path.dirname(src))
        z, j = os.path.join(src, pid + ".zip"), os.path.join(src, pid + ".json")
        return pid, (z if os.path.exists(z) else None), (j if os.path.exists(j) else None), src
    die(f"no <ID>.zip or <ID>.json matching '{key}' in packages/_inbox, ~/Downloads or packages/")


def logged_versions(pid):
    if not os.path.exists(LOG):
        return []
    vs = []
    for line in open(LOG, encoding="utf-8"):
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 3 and cells[2] == pid:
            m = re.match(r"v(\d+)", cells[3])
            vs.append(int(m.group(1)) if m else 1)
    return vs


def package_root(dest):
    """Shallowest folder holding README.pdf (or any README*), ignoring __MACOSX."""
    best = None
    for dp, dn, fn in os.walk(dest):
        dn[:] = [d for d in dn if d not in ("_scans", "__MACOSX", ".git")]
        names = [f.lower() for f in fn]
        if "readme.pdf" in names or any(n.startswith("readme") for n in names):
            depth = dp.count(os.sep)
            if best is None or depth < best[0] or (depth == best[0] and "readme.pdf" in names):
                best = (depth, dp)
    return best[1] if best else dest


def run(cmd, out_txt, timeout=3600):
    t = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=REPO)
        ok = p.returncode == 0
        err = (p.stderr or "").strip()
    except Exception as e:  # noqa: BLE001
        ok, err = False, str(e)
    if err:
        with open(out_txt, "w", encoding="utf-8") as fh:
            fh.write(err + "\n")
    return ok, time.time() - t, err


def pdf_to_text(pdf, out):
    if pdf and shutil.which("pdftotext"):
        subprocess.run(["pdftotext", "-layout", pdf, out], capture_output=True, timeout=300)
        return os.path.exists(out)
    return False


def inventory(root):
    by_ext, data, code, hidden, archives, docs = collections.Counter(), [], [], [], [], []
    total = 0
    for dp, dn, fn in os.walk(root):
        r = os.path.relpath(dp, root)
        for d in dn:
            if d.startswith(".") or d in ("__MACOSX", ".Rproj.user", ".ipynb_checkpoints"):
                hidden.append(os.path.normpath(os.path.join(r, d)) + "/")
        if "_scans" in dn and dp == root:
            dn.remove("_scans")
        for f in fn:
            p = os.path.normpath(os.path.join(r, f))
            ext = os.path.splitext(f)[1].lower()
            total += 1
            by_ext[ext or "(none)"] += 1
            if SKIP.search(p):
                continue
            if f.startswith((".", "~$")) or ext in (".rhistory", ".stswp") or f.lower() == "thumbs.db":
                hidden.append(p)
            if ext in DATA_EXT and not re.search(r"(data_hash_report|comparison_report|variable_inventory)\.csv$", f):
                data.append((p, os.path.getsize(os.path.join(dp, f))))
            elif ext in CODE_EXT:
                code.append(p)
            elif ext in (".zip", ".rar", ".7z", ".gz", ".tar"):
                archives.append(p)
            elif ext in (".pdf", ".docx", ".doc", ".pptx", ".png", ".jpg", ".jpeg"):
                docs.append(p)
    return total, by_ext, data, code, sorted(set(hidden)), archives, docs


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def json_digest(path):
    if not os.path.exists(path):
        return ["(no JSON checks run)"]
    txt = open(path, encoding="utf-8").read()
    out = [l for l in txt.splitlines() if l.startswith("Counts:")]
    for sec in ("FAIL", "WARN"):
        m = re.search(rf"^## {sec}\n(.*?)(?=^## |\Z)", txt, re.S | re.M)
        if m and m.group(1).strip():
            out += [f"**{sec}**", m.group(1).rstrip()]
    return out


def code_digest(path):
    if not os.path.exists(path):
        return ["(code scan missing)"]
    txt = open(path, encoding="utf-8").read()
    out = [l for l in txt.splitlines() if l.startswith("Totals:")]
    m = re.search(r"^## Hidden content\n(.*?)(?=^## |\Z)", txt, re.S | re.M)
    if m:
        out += [l for l in m.group(1).rstrip().splitlines() if not l.startswith("  - ")]
    allf = re.findall(r"^### `(.+?)`: (.+)$", txt, re.M)
    files = [x for x in allf if not SKIP.search(x[0])]
    if len(allf) > len(files):
        out.append(f"\n({len(allf) - len(files)} files with hits inside bundled ado/renv packages skipped: package authors)")
    if files:
        out.append(f"\nFiles with hits ({len(files)}; details in code_scan.md):")
        out += [f"- `{f}`: {k}" for f, k in files[:60]]
        if len(files) > 60:
            out.append(f"- … {len(files) - 60} more")
    return out


def data_digest(path):
    """Only the lines that need a human: flags, hits, free text, unreadable files."""
    if not os.path.exists(path):
        return ["(data scan missing)"]
    keep = re.compile(r"HIT |FREE TEXT|-- NUMERIC|-- GPS\?|\[HIT \d+\]|COULD NOT OPEN|LARGE|not handled|read by hand|SCAN ERROR|"
                      r"-- FLAGGED variable names/labels: (?!none)|QUASI-ID|COLUMN ERRORS|ID \+ PLACE|LINK on |NOT FULLY SCANNED")
    out, cur, nfiles, cur_str, cur_printed = [], None, 0, None, False
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("====="):
            nfiles += 1
            cur, cur_printed, cur_str = line.strip("= ").strip(), False, None
            if SKIP.search(cur.split(" |")[0]):
                cur = None
            continue
        if line.lstrip().startswith("## "):
            cur_str = line.strip()[3:].split(" |")[0]
        if cur and keep.search(line):
            if not cur_printed:
                out.append(f"\n`{cur}`")
                cur_printed = True
            s = line.strip()
            if s.startswith("HIT") and cur_str:
                s = f"{cur_str}: {s}"
            out.append(f"- {s[:300]}")
    return [f"{nfiles} files/sheets scanned; only files with something to look at are listed."] + out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", help="package number (804) or full ID (PP_PAK_2026_804)")
    ap.add_argument("--version", type=int)
    ap.add_argument("--force", action="store_true", help="overwrite an existing packages/<ID>/v<N>/")
    ap.add_argument("--skip-data", action="store_true", help="skip scan_data.R (very large packages)")
    a = ap.parse_args()

    pid, zp, jp, src = find_inputs(a.key)
    prev = logged_versions(pid)
    existing = re.fullmatch(r"v(\d+)", os.path.basename(src))
    if existing and not a.force:
        die(f"no new files for {pid}; it is already set up in {rel(src)}. Use --force to redo it, "
            "or put the new version's zip/json in packages/_inbox or ~/Downloads.")
    ver = a.version or (int(existing.group(1)) if existing else (max(prev) + 1 if prev else 1))
    dest = os.path.join(PKGS, pid, f"v{ver}")
    scans = os.path.join(dest, "_scans")
    if os.path.exists(dest) and os.listdir(dest) and not a.force:
        die(f"{rel(dest)} already exists. Use --force to redo it or --version N for another version.")
    if a.force and os.path.exists(dest):
        for x in os.listdir(dest):
            if os.path.join(dest, x) not in (os.path.join(dest, pid + ".zip"), os.path.join(dest, pid + ".json")):
                p = os.path.join(dest, x)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(scans, exist_ok=True)

    move = src in (INBOX, PKGS)
    for f in (zp, jp):
        if f:
            target = os.path.join(dest, os.path.basename(f))
            if os.path.abspath(f) != os.path.abspath(target):
                (shutil.move if move else shutil.copy2)(f, target)
    zp = os.path.join(dest, pid + ".zip") if zp else None
    jp = os.path.join(dest, pid + ".json") if jp else None
    print(f"{pid} v{ver} -> {rel(dest)} ({'moved' if move else 'copied'} from {src})")

    steps = []
    if zp:
        with open(os.path.join(scans, "zip_listing.txt"), "w", encoding="utf-8") as fh:
            subprocess.run(["unzip", "-l", zp], stdout=fh, text=True)
        r = subprocess.run(["unzip", "-q", "-o", zp, "-d", dest], capture_output=True, text=True)
        steps.append(("unzip", r.returncode in (0, 1), 0, r.stderr.strip()))
    root = package_root(dest)
    print(f"package root: {rel(root)}")

    readme = os.path.join(root, "README.pdf")
    reports = glob.glob(os.path.join(root, "reproducibility_report*.pdf")) or \
        glob.glob(os.path.join(dest, "**", "reproducibility_report*.pdf"), recursive=True)
    has_readme = pdf_to_text(readme if os.path.exists(readme) else None, os.path.join(scans, "README.txt"))
    has_report = pdf_to_text(reports[0] if reports else None, os.path.join(scans, "report.txt"))

    py = sys.executable
    if jp:
        print("running check_metadata.py …")
        cmd = [py, "scripts/check_metadata.py", jp, "--package", root, "--out", os.path.join(scans, "json_checks_auto.md")]
        if reports:
            cmd += ["--report", reports[0]]
        steps.append(("check_metadata.py", *run(cmd, os.path.join(scans, "json_checks.stderr.txt"))))
    print("running scan_code.py …")
    steps.append(("scan_code.py", *run([py, "scripts/scan_code.py", root, "--out", os.path.join(scans, "code_scan.md")],
                                       os.path.join(scans, "code_scan.stderr.txt"))))
    if not a.skip_data:
        print("running scan_data.R (can take a while) …")
        steps.append(("scan_data.R", *run(["Rscript", "scripts/scan_data.R", root, os.path.join(scans, "data_scan.txt")],
                                          os.path.join(scans, "data_scan.stderr.txt"))))

    total, by_ext, data, code, hidden, archives, docs = inventory(root)
    L = [f"# Prep summary: {pid} v{ver}", "",
         f"- Folder: `{rel(dest)}`",
         f"- Package root: `{rel(root)}`",
         f"- Zip: {'`' + os.path.basename(zp) + '` ' + human(os.path.getsize(zp)) if zp else '**MISSING**'}",
         f"- JSON: {'`' + os.path.basename(jp) + '`' if jp else '**MISSING** (Part B cannot be done)'}",
         f"- README text: {'`_scans/README.txt`' if has_readme else '**no README.pdf found**'}",
         f"- Report text: {'`_scans/report.txt`' if has_report else '**no reproducibility report found**'}",
         f"- Earlier reviews in _LOG.md: {', '.join(f'v{v}' for v in prev) if prev else 'none'}"
         + (" → re-review: compare with the previous report in reports/" if prev else ""),
         "", "## Script runs"]
    for name, ok, secs, err in steps:
        L.append(f"- {name}: {'ok' if ok else '**FAILED**'}" + (f" ({secs:.0f}s)" if secs else "")
                 + (f" — {err.splitlines()[-1][:200]}" if (err and not ok) else ""))
    if a.skip_data:
        L.append("- scan_data.R: **skipped** (--skip-data)")
    ds = os.path.join(scans, "data_scan.txt")
    if os.path.exists(ds):
        txt = open(ds, encoding="utf-8", errors="replace").read()
        nfs = len(re.findall(r"^  NOT FULLY SCANNED:", txt, re.M))
        nlink = len(re.findall(r"^  LINK on ", txt, re.M))
        if nfs:
            L.append(f"- **WARNING: {nfs} data files/sheets were NOT fully scanned** (read error, crash or size limit). "
                     "PII in them was not checked by the script: see the end of data_scan.txt and check them by hand.")
        if nlink:
            L.append(f"- **{nlink} cross-file ID links** between files with different place columns: check the merged "
                     "combination (end of data_scan.txt).")
    L += ["", "## Inventory",
          f"{total} files. By extension: " + ", ".join(f"{e} {n}" for e, n in by_ext.most_common(15)),
          "", f"**Data files ({len(data)}, excluding ado/renv):**"]
    L += [f"- `{p}` ({human(s)})" for p, s in sorted(data)[:80]]
    if len(data) > 80:
        L.append(f"- … {len(data) - 80} more (see zip_listing.txt)")
    L += ["", f"**Code files:** {len(code)}", f"**Hidden / system files:** {', '.join(f'`{h}`' for h in hidden) or 'none'}",
          f"**Nested archives (unpack and review):** {', '.join(f'`{x}`' for x in archives) or 'none'}",
          f"**Documents / images to open by hand:** {len(docs)}"]
    figs = [d for d in docs if re.search(r"(^|/)(figures?|graphs?|plots?|outputs?|original)(/|$)", d, re.I)]
    L += [f"- `{d}`" for d in docs if d not in figs][:40]
    if figs:
        L.append(f"- plus {len(figs)} exported figures/outputs (glance at a few; see zip_listing.txt)")
    L += ["", "## JSON checks (json_checks_auto.md)", *json_digest(os.path.join(scans, "json_checks_auto.md")),
          "", "## Code / document scan (code_scan.md)", *code_digest(os.path.join(scans, "code_scan.md")),
          "", "## Data scan (data_scan.txt)", *data_digest(os.path.join(scans, "data_scan.txt")), ""]
    with open(os.path.join(scans, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print(f"wrote {rel(os.path.join(scans, 'SUMMARY.md'))}")
    if any(not s[1] for s in steps):
        sys.exit(2)


if __name__ == "__main__":
    main()
