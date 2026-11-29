---
title: "MC9S12X (HCS12) Pinout"
status: draft
tags: [hardware, mcu, mc9s12, hcs12, bdm, pinout]
mcu: "MC9S12X (HCS12 family)"
core: "HCS12X (16-bit, Freescale/NXP)"
debug_interface: "BDM (Background Debug Mode)"
date_created: "2026-11-28"
related:
  - "[[02-Analysis/Notes/Brose]]"
  - "[[05-Tools/Workflows/Firmware Extraction]]"
---

# MC9S12X (HCS12) Pinout

**The Freescale/NXP 16-bit HCS12 — used in Brose drive units (and automotive ECUs).**

| Property | Value |
|---|---|
| Core | HCS12X (16-bit) |
| Flash | up to 1 MB (S12X) |
| Debug | **BDM** (Background Debug Mode) — *not* SWD/JTAG |
| Programmer | **VVDI-Prog / X-Prog / BDM programmer** |

## BDM — the debug interface (the important bit)

HCS12 uses **BDM**, a single-wire background debug mode. It's a *different* tool entirely from ST-Link/SWD. The common programmers are **VVDI-Prog**, **X-Prog**, or a dedicated BDM pod.

```
MC9S12X target         BDM programmer (VVDI-Prog / X-Prog)
--------------         -----------------------------------
BKGD  (background)  ---  BKGD
GND                ---  GND
VDD                ---  VDD
RESET              ---  RESET
```

## Flash / dump

```bash
# VVDI-Prog / X-Prog are GUI tools; select the MC9S12X part, read flash to file.
# (No CLI equivalent like st-flash — BDM is vendor-tool territory.)
```

## e-bike relevance

- **Brose** — the drive unit uses an HCS12-family MCU (or a derivative). It's automotive-grade and **encrypted + signed** ([[02-Analysis/Notes/Brose]]).
- **RDP/security** — Brose locks the debug; BDM read of a locked part needs fault-injection or the vendor's unlock.

## Notes

- **BDM is not SWD/JTAG** — your ST-Link won't work; you need a BDM-capable programmer (VVDI-Prog/X-Prog are the standard).
- **Automotive heritage** — HCS12 is the classic automotive ECU MCU; Brose using it means the same BDM-tool ecosystem applies.
- **Encrypted firmware** — even a successful dump is encrypted ([[06-Docs/Standards/Firmware Signing (TEA ECDSA)]] is the scooter analogue; Brose uses AES).

## Related

- [[02-Analysis/Notes/Brose]] — the target + its crypto
- [[05-Tools/Workflows/Firmware Extraction]] — the chip-ID → tool table
- [[06-Docs/Standards/Fault Injection & Voltage Glitching]] — for a locked BDM part

## Tags

#hardware #mcu #mc9s12 #hcs12 #bdm #brose #pinout #ebike-firmware
