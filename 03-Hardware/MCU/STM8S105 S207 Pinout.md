---
title: "STM8S105 / STM8S207 Pinout"
status: draft
tags: [hardware, mcu, stm8, swim, pinout]
mcu: "STM8S105 / STM8S207"
core: "STM8 (8-bit)"
debug_interface: "SWIM (single-wire)"
date_created: "2026-11-28"
related:
  - "[[05-Tools/Gadgets/ST-Link]]"
  - "[[02-Analysis/Notes/TSDZ2]]"
  - "[[02-Analysis/Notes/KT_Generic]]"
---

# STM8S105 / STM8S207 Pinout

**The e-bike MCU for TSDZ2 (open-source OSF) and many KT controllers.**

| Property | Value |
|---|---|
| Core | STM8 (8-bit, 16 MHz) |
| Flash | 16–128 KB (S105: up to 32KB, S207: up to 128KB) |
| Debug | **SWIM** — single-wire, *not* SWD |
| Programmer | **ST-Link/V2 (genuine)** + `stm8flash` |

## SWIM — the debug interface (the important bit)

STM8 uses **SWIM**, not SWD. It's a *single* bidirectional pin. **Genuine ST-Link/V2 wires SWIM; most clones do not** — this is the #1 reason `stm8flash` "doesn't work" on a clone.

```
STM8 target          ST-Link/V2 (genuine)
-----------          --------------------
SWIM  (PD1)  ------  SWIM
NRST        ------  NRST  (reset, needed to enter SWIM)
GND         ------  GND
VDD         ------  3.3V  (or target self-powered)
```

## Flash / dump

```bash
# dump the flash (the TSDZ2 OSF target)
stm8flash -c stlinkv2 -p stm8s105c6 -r dump.bin

# write
stm8flash -c stlinkv2 -p stm8s105c6 -w firmware.ihx
```

## e-bike relevance

- **TSDZ2** — STM8S105 (the OSF open-source firmware runs here; flash at `0x8000`).
- **KT controllers** — STM8S105/207 variants.
- **No RDP** in the STM32 sense — SWIM dumps clean in practice (this is why TSDZ2/KT are "open" targets).

## Key differences vs STM32 (don't confuse them)

- **SWIM ≠ SWD** — different pin, different protocol, different tool path.
- **8-bit, no FPU** — the FOC (if any) is fixed-point.
- **Genuine ST-Link/V2 required for SWIM** (see [[05-Tools/Gadgets/ST-Link]] §SWIM gotcha).

## Related

- [[05-Tools/Gadgets/ST-Link]] — the programmer + the clone/SWIM gotcha
- [[03-Hardware/MCU/STM32F103xB Pinout]] — the ARM sibling
- [[02-Analysis/Notes/TSDZ2]] / [[02-Analysis/Notes/KT_Generic]]

## Tags

#hardware #mcu #stm8 #swim #pinout #ebike-firmware
