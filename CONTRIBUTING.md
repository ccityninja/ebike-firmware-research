# Contributing

This vault is a research record, so the bar is **traceability**: a reader must be
able to tell what was measured, what was read in a datasheet, and what is still a
guess. CI enforces the mechanical parts.

## Scope

Only publish work on hardware you own or are authorized to test. Notes describing
defeats of safety or anti-tamper interlocks (battery handshakes, speed limits,
signing) are research records, not usage guides — keep them accurate and keep the
safety consequences stated.

## Evidence levels

Every analysis note declares one value in frontmatter:

| `evidence:` | Means | Required in the note |
| --- | --- | --- |
| `cited` | Claims trace to a primary source linked in the note | the links |
| `hypothesis` | Core claim is unverified | a measurement procedure that would prove or refute it |
| `unverified` | No source and no procedure yet — a lead, not a finding | nothing; this is the honest default |

Precedence used by `normalize_frontmatter.py`: a note that describes speculation is
`hypothesis` even if it also carries citations; otherwise citations make it `cited`;
otherwise `unverified`.

Do not "upgrade" a note to `cited` because it reads confidently. A claim is `cited`
only when the link actually supports that specific claim.

## Frontmatter schema

Required for every note under `02-Analysis`, `03-Hardware`, `05-Tools`, `06-Docs`:

| Key | Rule |
| --- | --- |
| `title` | Non-empty; quoted if it contains `:` or `—` |
| `status` | One of `recon`, `draft`, `active-research`, `reference`, `complete` |
| `tags` | Flow list, e.g. `[hardware, mcu, stm32]` |
| `vendor` *or* `brand` | Analysis notes only (not `00-Index`) |
| `evidence` | Analysis notes only; one of `cited`, `hypothesis`, `unverified` |

Anything else (`mcu`, `package`, `related`, `date_created`, …) is allowed and
preserved. MOCs under `00-Meta/` and the root `README.md` / `index.md` /
`Master Playbook.md` are exempt.

## Linking

- Use vault-absolute wiki links: `[[02-Analysis/Notes/Bafang]]`.
- Never use bare section prefixes — `[[Tools/...]]`, `[[Vendor/...]]` and
  `[[Standards/...]]` do not exist. The real prefixes are `02-Analysis`,
  `03-Hardware`, `05-Tools`, `06-Docs`.
- Notes may be linked without the `.md` suffix. **Non-note files need their
  extension**: `[[05-Tools/Scripts/patch_binary.py]]`.
- Files live in `00-Meta`, `02-Analysis`, `03-Hardware`, `05-Tools`, `06-Docs`.
  The gaps at `01-` and `04-` are reserved and intentionally unused — do not
  renumber directories, it breaks every link.

## Adding a note

1. Copy the closest template from `00-Meta/Templates/`.
2. Fill the frontmatter; set `status: draft` and `evidence: unverified` until it
   is actually checked.
3. Link it from the relevant MOC (`00-Meta/MOCs/...`) — an unlinked note is
   invisible in Obsidian and fails the orphan check.
4. Run the checks below.

## Local checks

```bash
python -m venv .venv && . .venv/bin/activate
pip install pytest pyyaml

pytest tests/ -q                     # tool tests
python 05-Tools/Scripts/check_wikilinks.py    # every [[link]] resolves
python 05-Tools/Scripts/check_frontmatter.py  # schema
python 05-Tools/Scripts/build_evidence_matrix.py --check  # matrix is current
```

`normalize_frontmatter.py` fixes missing `title`/`status`/`tags`/`evidence` and is
safe to re-run; `--check` reports without writing.

## Pull requests

- One topic per PR; repo-surface changes (CI, templates) separate from new research.
- State which claims in a changed note are `cited` versus `hypothesis`.
- Do not reformat unrelated notes — it makes the diff unreviewable.

## Safety and legal

Derestricted e-bikes are illegal on public roads in most jurisdictions. Bypassing a
BMS handshake removes over-current, over-temperature and cell-mismatch protections.
Document such work for research and repair; do not present it as a riding or
charging recommendation.
