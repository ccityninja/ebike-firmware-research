#!/usr/bin/env python3
"""Normalize note frontmatter to the vault schema.

Usage: python 05-Tools/Scripts/normalize_frontmatter.py [--check] [--root PATH]

Rules (see CONTRIBUTING.md):
  * every note gets ``title`` (existing, else first H1, else filename)
  * every note gets a canonical ``status``
  * ``02-Analysis/Notes`` notes get ``vendor`` (or keep ``brand``) and ``evidence``
  * unknown keys and their order are preserved; nothing else is rewritten

``--check`` reports what would change and exits 1 instead of writing.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {"00-Meta"}  # MOCs/navigation are structural, not research notes
SKIP_FILES = {"README.md", "index.md", "Master Playbook.md"}
FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
KEY_RE = re.compile(r"^([a-z_]+):", re.MULTILINE)

STATUS_MAP = {
    "deep-reference": "reference",
    "working-reference": "reference",
    "master-playbook": "reference",
    "research-complete": "complete",
    "recon": "recon",
    "draft": "draft",
    "active-research": "active-research",
}
CANONICAL_STATUS = {"recon", "draft", "active-research", "reference", "complete"}
EVIDENCE_ORDER = ("cited", "hypothesis", "unverified")


def canonical_status(raw: str) -> str:
    value = raw.strip().strip('"').strip("'")
    value = re.split(r"\s+[—-]\s+", value)[0].strip()
    return STATUS_MAP.get(value, value if value in CANONICAL_STATUS else "draft")


def derive_evidence(body: str) -> str:
    if re.search(r"hypothes", body, re.I):
        return "hypothesis"
    if re.search(r"https?://", body):
        return "cited"
    return "unverified"


TAG_DEFAULTS = {
    "Notes": "analysis", "MCU": "hardware", "JTAG": "hardware", "PCB": "hardware",
    "Standards": "standard", "Workflows": "workflow", "Gadgets": "tool",
    "Scripts": "tool", "Configs": "tool", "Community": "community",
}


def default_tag(path: Path) -> str:
    for part in reversed(path.parts[:-1]):
        if part in TAG_DEFAULTS:
            return TAG_DEFAULTS[part]
    return "note"


def split_blocks(fm: str) -> list[list[str]]:
    """Split frontmatter into per-key blocks so multi-line lists survive a reorder."""
    blocks: list[list[str]] = []
    for line in fm.split("\n"):
        if re.match(r"^[a-z_]+:", line):
            blocks.append([line])
        elif blocks:
            blocks[-1].append(line)
    return blocks


def derive_vendor(path: Path, keys: set[str]) -> str | None:
    if "vendor" in keys or "brand" in keys:
        return None
    stem = path.stem
    if stem.startswith("00-"):
        return None
    first = re.split(r"[ _]", stem)[0]
    return first if first.isalpha() else None


def process(path: Path, root: Path) -> tuple[str, list[str]]:
    text = path.read_text(encoding="utf-8")
    match = FM_RE.match(text)
    body = text[match.end():] if match else text
    fm = match.group(1) if match else ""
    blocks = split_blocks(fm)
    by_key = {b[0].split(":", 1)[0]: b for b in blocks}
    changes: list[str] = []

    if not fm:
        changes.append("create frontmatter")

    # title
    if "title" not in by_key:
        h1 = H1_RE.search(body)
        title = (h1.group(1).strip() if h1 else path.stem).replace('"', "")
        by_key["title"] = [f'title: "{title}"']
        changes.append("+title")

    # status (canonical)
    if "status" in by_key:
        block = by_key["status"]
        raw = block[0].split(":", 1)[1]
        fixed = canonical_status(raw)
        if fixed != raw.strip().strip('"').strip("'"):
            block[0] = f"status: {fixed}"
            changes.append(f"status→{fixed}")
    else:
        by_key["status"] = ["status: draft"]
        changes.append("+status")

    # tags
    if "tags" not in by_key:
        by_key["tags"] = [f"tags: [{default_tag(path)}]"]
        changes.append("+tags")

    rel = path.relative_to(root).as_posix()
    if rel.startswith("02-Analysis/Notes/"):
        vendor = derive_vendor(path, set(by_key))
        if vendor:
            by_key["vendor"] = [f"vendor: {vendor}"]
            changes.append(f"+vendor={vendor}")
        if "evidence" not in by_key:
            value = derive_evidence(body)
            by_key["evidence"] = [f"evidence: {value}"]
            changes.append(f"+evidence={value}")

    order = ["title", "status"] + [k for k in by_key if k not in ("title", "status")]
    if [b[0].split(":", 1)[0] for b in blocks] != order:
        changes.append("reorder")

    if not changes:
        return text, []

    new_fm = "\n".join("\n".join(by_key[k]) for k in order)
    return f"---\n{new_fm}\n---\n{body}", changes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    changed = 0
    for path in sorted(root.rglob("*.md")):
        if ".git" in path.parts or path.name in SKIP_FILES:
            continue
        rel = path.relative_to(root).as_posix()
        if any(rel.startswith(d + "/") for d in SKIP_DIRS):
            continue
        new, changes = process(path, root)
        if changes:
            changed += 1
            print(f"{'WOULD ' if args.check else ''}update {rel}: {', '.join(changes)}")
            if not args.check:
                path.write_text(new, encoding="utf-8")
    print(f"{changed} note(s) {'would change' if args.check else 'updated'}")
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
