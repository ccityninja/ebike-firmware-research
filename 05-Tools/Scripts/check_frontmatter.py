#!/usr/bin/env python3
"""Validate note frontmatter against the vault schema (see CONTRIBUTING.md).

Usage: python 05-Tools/Scripts/check_frontmatter.py [--root PATH]

Exit codes: 0 = schema satisfied, 1 = violations printed.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CONTENT_DIRS = ("02-Analysis", "03-Hardware", "05-Tools", "06-Docs")
SKIP_FILES = {"README.md", "index.md", "Master Playbook.md"}
STATUS = {"recon", "draft", "active-research", "reference", "complete"}
EVIDENCE = {"cited", "hypothesis", "unverified"}

FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
KEY_RE = re.compile(r"^([a-z_]+):\s*(.*)$", re.MULTILINE)


def parse(fm: str) -> dict[str, str]:
    return {m.group(1): m.group(2).strip().strip('"').strip("'")
            for m in KEY_RE.finditer(fm)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    problems: list[str] = []

    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if ".git" in path.parts or path.name in SKIP_FILES:
            continue
        if not any(rel.startswith(d + "/") for d in CONTENT_DIRS):
            continue

        match = FM_RE.match(path.read_text(encoding="utf-8"))
        if not match:
            problems.append(f"{rel}: no frontmatter")
            continue
        fm = parse(match.group(1))

        for key in ("title", "status", "tags"):
            if not fm.get(key):
                problems.append(f"{rel}: missing `{key}`")
        if fm.get("status") and fm["status"] not in STATUS:
            problems.append(f"{rel}: status '{fm['status']}' not in {sorted(STATUS)}")
        if "evidence" in fm and fm["evidence"] not in EVIDENCE:
            problems.append(f"{rel}: evidence '{fm['evidence']}' not in {sorted(EVIDENCE)}")

        if rel.startswith("02-Analysis/Notes/") and not path.name.startswith("00-"):
            if not (fm.get("vendor") or fm.get("brand")):
                problems.append(f"{rel}: analysis note missing `vendor` (or `brand`)")
            if "evidence" not in fm:
                problems.append(f"{rel}: analysis note missing `evidence`")

    if problems:
        print(f"{len(problems)} frontmatter problem(s):")
        for p in problems:
            print(f"  {p}")
        return 1
    print("frontmatter OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
