## What changed

<!-- One topic per PR. Repo-surface changes (CI, templates) separate from new research. -->

## Notes touched

<!-- List vault paths. For each, say whether its `evidence:` level changed. -->

| Note | Evidence before | Evidence after |
| --- | --- | --- |
| | | |

## Checks

- [ ] `pytest tests/ -q`
- [ ] `python 05-Tools/Scripts/check_wikilinks.py`
- [ ] `python 05-Tools/Scripts/check_frontmatter.py`
- [ ] `python 05-Tools/Scripts/build_evidence_matrix.py --check`
- [ ] `npx markdownlint-cli2 "**/*.md"`

## Claims

- [ ] New claims are backed by a linked primary source, **or** marked `hypothesis`
      with a measurement procedure.
- [ ] No claim was upgraded to `cited` without a source that supports that specific claim.
- [ ] Safety-relevant statements still state the consequence (illegal road use,
      BMS protections removed).
