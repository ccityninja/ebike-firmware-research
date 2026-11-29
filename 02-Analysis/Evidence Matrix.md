---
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

## Summary

| Evidence | Notes |
| --- | --- |
| `cited` | 14 |
| `hypothesis` | 2 |
| `unverified` | 1 |

| Status | Notes |
| --- | --- |
| `active-research` | 9 |
| `complete` | 3 |
| `draft` | 2 |
| `reference` | 3 |

## Analysis notes

| Note | Vendor | Status | Evidence | Sources | Words |
| --- | --- | --- | --- | --- | --- |
| [[02-Analysis/Notes/ASI_Accel]] | Accelerated Systems Inc. (ASI) | `active-research` | `cited` | 7 | 2740 |
| [[02-Analysis/Notes/Ananda]] | Ananda Drive Techniques (Suzhou) | `active-research` | `hypothesis` | 8 | 2786 |
| [[02-Analysis/Notes/Bafang]] | Bafang | `reference` | `cited` | 210 | 14342 |
| [[02-Analysis/Notes/Bosch BES3 Transport Surface]] | Bosch | `draft` | `cited` | 9 | 1446 |
| [[02-Analysis/Notes/Bosch CAN Bitrate UDS]] | Bosch | `draft` | `cited` | 8 | 1062 |
| [[02-Analysis/Notes/Bosch]] | Bosch | `reference` | `cited` | 109 | 7197 |
| [[02-Analysis/Notes/Brose]] | Brose | `reference` | `cited` | 80 | 6647 |
| [[02-Analysis/Notes/KT_Generic]] | Kunteng (KT), BMSBattery S-series, generic clones | `active-research` | `cited` | 14 | 2754 |
| [[02-Analysis/Notes/Kelly]] | Kelly Controls (SinoKelly, Ningbo) | `active-research` | `cited` | 10 | 3119 |
| [[02-Analysis/Notes/Panasonic]] | Panasonic | `complete` | `cited` | 25 | 3634 |
| [[02-Analysis/Notes/Phaserunner]] | Grin Technologies (hardware lineage: Accelerated Systems Inc.) | `active-research` | `cited` | 9 | 2427 |
| [[02-Analysis/Notes/Shimano]] | Shimano | `complete` | `hypothesis` | 44 | 8443 |
| [[02-Analysis/Notes/TSDZ2]] | Tongsheng | `active-research` | `cited` | 19 | 3553 |
| [[02-Analysis/Notes/VESC_Based]] | Benjamin Vedder / Trampa / community | `active-research` | `cited` | 14 | 3429 |
| [[02-Analysis/Notes/VOTOL]] | SIAECOSYS (VOTOL brand), Wuxi | `active-research` | `cited` | 10 | 2844 |
| [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] | Xiaomi (Mijia), Ninebot, Segway (one company), plus Razor/Gotrax/Hover-1 & EUCs | `active-research` | `unverified` | 0 | 1399 |
| [[02-Analysis/Notes/Yamaha]] | Yamaha | `complete` | `cited` | 49 | 7485 |

## No external source (1)

- [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] — `unverified`

## Thin notes (< 600 words)

_None._
