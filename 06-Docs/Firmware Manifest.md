---
title: "Firmware Manifest"
status: reference
tags: [firmware, manifest, reproducibility, reference]
date_created: "2026-11-29"
---

# Firmware Manifest

Every byte offset, patch, and checksum in this vault is only reproducible against a
specific image. This page is the canonical list of the images the research was done
on. Add an entry **before** citing an offset in a note.

## How to add an entry

```bash
sha256sum firmware.bin
```

| Field | Rule |
| --- | --- |
| Version / build | The vendor's version string exactly as reported, plus any build/date code |
| SHA256 | Lowercase 64-hex; the image actually analysed, not a re-download |
| Size | Optional but useful for spotting a wrong dump |
| Source | Where it came from: vendor updater, dumped via SWD, community archive |
| Notes | Readout protection state, whether the dump is partial, known corruption |

Do not commit the images themselves — they are vendor copyrighted. Commit the hash
and the provenance.

## Images

_No images registered yet._ The brand notes describe firmware behaviour without a
recorded image hash; each claim is only as good as the image it was measured on.
Add rows as images are catalogued.

| Vendor | Model / version | SHA256 | Size | Source | Notes |
| --- | --- | --- | --- | --- | --- |
| _example: empty_ | | | | | |

## Related

- [[02-Analysis/Evidence Matrix]] — what each note's claims currently rest on
- [[05-Tools/Workflows/Firmware Extraction]] — producing the dump
- [[05-Tools/Scripts/patch_binary.py]] — patching it
