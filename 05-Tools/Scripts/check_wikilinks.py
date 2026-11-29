#!/usr/bin/env python3
"""Validate every Obsidian [[wikilink]] in the vault.

Usage: python 05-Tools/Scripts/check_wikilinks.py [--root PATH]

Exit codes: 0 = all links resolve, 1 = at least one broken link.

Links whose target contains ``{{...}}`` are template placeholders and are
skipped. External (http/https) links are not checked here.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

LINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
# Links shown as examples inside code are not vault links.
CODE_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
IGNORED_DIRS = {".git", "node_modules", ".npmcache", ".venv", ".venv-tests", "__pycache__"}


def strip_code(text: str) -> str:
    return INLINE_CODE_RE.sub("", CODE_FENCE_RE.sub("", text))


def index_vault(root: Path) -> tuple[set[str], set[str]]:
    """Return (all relative paths, extension-less stems of Markdown notes).

    Only Markdown notes may be linked without a suffix, matching Obsidian:
    a link to a non-note file (e.g. ``.py``) must spell out the extension.
    """
    full, stems = set(), set()
    for path in root.rglob("*"):
        if not path.is_file() or IGNORED_DIRS & set(path.parts):
            continue
        rel = path.relative_to(root).as_posix()
        full.add(rel)
        if path.suffix == ".md":
            stems.add(Path(rel).with_suffix("").as_posix())
    return full, stems


def resolves(target: str, full: set[str], stems: set[str]) -> bool:
    target = target.strip()
    if target in full or target in stems:
        return True
    # Obsidian also resolves by bare filename anywhere in the vault.
    base = Path(target).name
    return any(p.rsplit("/", 1)[-1] == base for p in stems)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    full, stems = index_vault(root)
    broken: Counter[tuple[str, str]] = Counter()
    checked = skipped = 0

    for md in sorted(root.rglob("*.md")):
        if IGNORED_DIRS & set(md.parts):
            continue
        text = strip_code(md.read_text(encoding="utf-8", errors="replace"))
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if "{{" in target:
                skipped += 1
                continue
            checked += 1
            if not resolves(target, full, stems):
                broken[(target, md.relative_to(root).as_posix())] += 1

    print(f"checked {checked} wikilinks ({skipped} template placeholders skipped)")
    if broken:
        print(f"broken: {sum(broken.values())}")
        for (target, source), _ in sorted(broken.items()):
            print(f"  {source} -> [[{target}]]")
        return 1
    print("all wikilinks resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
