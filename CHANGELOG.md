# Changelog

All notable changes to this vault. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
the vault is versioned by [CITATION.cff](CITATION.cff).

## [Unreleased]

### Added
- `CONTRIBUTING.md` — evidence levels, frontmatter schema, linking rules.
- `06-Docs/Glossary.md` — shared terminology across notes.
- `02-Analysis/Evidence Matrix.md` — generated view of each note's declared
  evidence level, source count and length.
- `06-Docs/Firmware Manifest.md` — canonical image hashes for reproducibility.
- `05-Tools/Scripts/check_frontmatter.py`, `normalize_frontmatter.py`,
  `build_evidence_matrix.py`.
- Issue forms for note gaps and claim corrections, plus a PR template.

### Changed
- Frontmatter normalized across 65 notes: canonical `status` values, `title` and
  `tags` everywhere, `evidence` on analysis notes.
- Templates now link to real vault paths (`05-Tools/…`, `02-Analysis/…`,
  `06-Docs/…`) instead of nonexistent `Tools/`, `Vendor/`, `Standards/` prefixes.
- `03-Hardware/PCB/Board-Level Notes.md` added so the pinout template's PCB link resolves.
- Hardware MOC lists all seven MCU pinouts (six were previously orphaned).
- CI also validates frontmatter, the evidence matrix, and Markdown style.

### Fixed
- `02-Analysis/Notes/Bosch.md`, `Brose.md` had no frontmatter and referenced a
  stale `01-Research/eBike-Firmware/` vault path.

## [0.1.1] - 2026-11-29

### Added
- `README.md` (GitHub landing page), `LICENSE` (MIT), CI workflow.
- `05-Tools/Scripts/check_wikilinks.py`, `tests/test_patch_binary.py`.

### Fixed
- `patch_binary.py`: verification now replays against the original buffer; the CLI
  aborts without writing on failure; Thumb/ARM alignment is checked; missing
  `crcmod`/PyYAML fail explicitly instead of returning checksum 0.
- Broken Ghidra script link; 14-vendor count reconciled with the Xiaomi/Ninebot note.

## [0.1.0] - 2026-11-28

### Added
- Initial research vault: brand notes, standards, hardware pinouts, tool workflows.
- Second commit: 17 new analysis notes, 14 hardware pinouts, 13 standards docs,
  and the extraction/analysis/patching scripts.
