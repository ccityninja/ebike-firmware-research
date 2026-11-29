#!/usr/bin/env python3
"""Generate 02-Analysis/Evidence Matrix.md from note frontmatter.

The matrix is derived state: it reports what each note *declares* (status,
evidence level) plus two mechanical facts (external sources, word count). It does
not judge the notes.

Usage:
  python 05-Tools/Scripts/build_evidence_matrix.py            # write
  python 05-Tools/Scripts/build_evidence_matrix.py --check    # fail if stale
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

OUT = "02-Analysis/Evidence Matrix.md"
FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
KEY_RE = re.compile(r"^([a-z_]+):\s*(.*)$", re.MULTILINE)

HEADER = """---
title: "Evidence Matrix"
status: reference
tags: [analysis, evidence, index]
date_created: "2026-11-29"
---

# Evidence Matrix

Derived, not hand-written: `05-Tools/Scripts/build_evidence_matrix.py` reads each
note's frontmatter and two mechanical facts (external source links, word count).
CI fails if this file is stale, so refresh it with:

```bash
python 05-Tools/Scripts/build_evidence_matrix.py
```

Evidence levels are defined in [[CONTRIBUTING]]. `unverified` is the honest default
for a note that carries neither a primary source nor a measurement procedure.

"""


def parse(path: Path) -> dict[str, str]:
    match = FM_RE.match(path.read_text(encoding="utf-8"))
    if not match:
        return {}
    return {m.group(1): m.group(2).strip().strip('"').strip("'")
            for m in KEY_RE.finditer(match.group(1))}


def collect(root: Path) -> list[dict[str, object]]:
    rows = []
    for path in sorted(root.glob("02-Analysis/Notes/*.md")):
        if path.name.startswith("00-"):
            continue
        text = path.read_text(encoding="utf-8")
        fm = parse(path)
        rows.append({
            "note": path.stem,
            "vendor": fm.get("vendor") or fm.get("brand") or "—",
            "status": fm.get("status", "—"),
            "evidence": fm.get("evidence", "—"),
            "sources": len(re.findall(r"https?://", text)),
            "words": len(re.findall(r"\w+", text)),
        })
    return rows


def render(rows: list[dict[str, object]]) -> str:
    counts = Counter(str(r["evidence"]) for r in rows)
    statuses = Counter(str(r["status"]) for r in rows)
    out = [HEADER.rstrip("\n"), "", "## Summary", "",
           "| Evidence | Notes |", "| --- | --- |"]
    for level in ("cited", "hypothesis", "unverified"):
        out.append(f"| `{level}` | {counts.get(level, 0)} |")
    out += ["", "| Status | Notes |", "| --- | --- |"]
    for status, n in sorted(statuses.items()):
        out.append(f"| `{status}` | {n} |")
    out += ["", "## Analysis notes", "",
            "| Note | Vendor | Status | Evidence | Sources | Words |",
            "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        out.append(
            f"| [[02-Analysis/Notes/{r['note']}]] | {r['vendor']} | `{r['status']}` | "
            f"`{r['evidence']}` | {r['sources']} | {r['words']} |")
    unsourced = [r for r in rows if r["sources"] == 0]
    out += ["", f"## No external source ({len(unsourced)})", ""]
    if unsourced:
        out += [f"- [[02-Analysis/Notes/{r['note']}]] — `{r['evidence']}`" for r in unsourced]
    else:
        out.append("_None._")
    out += ["", "## Thin notes (< 600 words)", ""]
    thin = [r for r in rows if r["words"] < 600]
    if thin:
        out += [f"- [[02-Analysis/Notes/{r['note']}]] — {r['words']} words" for r in thin]
    else:
        out.append("_None._")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    target = root / OUT
    content = render(collect(root))

    if args.check:
        current = target.read_text(encoding="utf-8") if target.exists() else ""
        if current != content:
            print(f"{OUT} is stale — run 05-Tools/Scripts/build_evidence_matrix.py")
            return 1
        print("evidence matrix current")
        return 0

    target.write_text(content, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
