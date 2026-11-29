---
title: "TMPM475 Pinout"
status: draft
tags: [hardware, mcu, tmpm475, toshiba, swd, pinout]
mcu: "TMPM475"
core: "ARM Cortex-M4F (Toshiba TXZ series)"
debug_interface: "SWD"
date_created: "2026-11-28"
related:
  - "[[05-Tools/Gadgets/ST-Link]]"
  - "[[02-Analysis/Notes/Shimano]]"
---

# TMPM475 Pinout

**The Toshiba TXZ-series Cortex-M4F — the MCU inside Shimano STEPS drive units.**

| Property | Value |
|---|---|
| Core | ARM Cortex-M4F (Toshiba TXZ family) |
| Debug | **SWD** |
| Programmer | ST-Link / OpenOCD / J-Link (TXZ needs a matching target config) |
| Protection | RDP-equivalent + firmware signing |

## SWD wiring

```
TMPM475 target         ST-Link / J-Link
--------------         ----------------
SWDIO  ---------------  SWDIO
SWCLK  ---------------  SWCLK
GND     ---------------  GND
3V3     ---------------  3.3V
NRST    ---------------  NRST
```

## Notes — this is the hard one

- **Toshiba TXZ** is *not* STM32 — OpenOCD needs a **TXZ-specific target config** (or J-Link, which has better TXZ support). Generic `stm32f3x.cfg` won't map the flash.
- **Shimano signs + encrypts** the firmware ([[02-Analysis/Notes/Shimano]]) — a raw dump is only the *start*; you then face the signature/encryption layer.
- **RDP-equivalent** — Shimano locks the debug port; expect fault-injection ([[06-Docs/Standards/Fault Injection & Voltage Glitching]]) for a locked unit.

## e-bike relevance

- **Shimano STEPS** (E8000/EP8/EP6) — the TMPM475 (or a sibling TXZ part) is the drive-unit MCU.
- The **SM-PCE1 / E-Tube** dealer interface ([[06-Docs/Standards/Dealer Tool & Dongle Emulation]]) is the *softer* path than SWD-glitching a locked TXZ.

## Related

- [[02-Analysis/Notes/Shimano]] — the target + its crypto
- [[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — the softer unlock path
- [[06-Docs/Standards/Fault Injection & Voltage Glitching]] — for the locked debug port

## Tags

#hardware #mcu #tmpm475 #toshiba #txz #swd #shimano #pinout #ebike-firmware
