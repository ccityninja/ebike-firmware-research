---
title: "Workflow — TSDZ2 Firmware Flash via ST-Link (OSF)"
status: draft
tags: [workflow, tsdz2, flashing, stlink, osf]
date_created: "2026-11-28"
---

# Workflow — TSDZ2 Firmware Flash via ST-Link (OSF)

**Goal:** Flash the open-source TSDZ2 firmware (OSF, casainho) onto a Tongsheng
TSDZ2 motor controller using an ST-Link over the SWIM interface.

## What you need

- **ST-Link/v2** (clone ~$5) or v3 — [[05-Tools/Gadgets/ST-Link]]
- **`stm8flash`** (or ST Visual Programmer on Windows)
- OSF firmware + the OSEC config tool — from
  [OpenSource-EBike-firmware/TSDZ2-Smart-EBike](https://github.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike)

## Step 1 — Open the motor and find the header

- TSDZ2 has a 4-pin (or 5-pin) programming header on the controller PCB:
  `SWIM / GND / 5V / RST` (some revisions add `VDD`).
- Confirm the pin order against the TSDZ2 wiki before wiring.

## Step 2 — Wire the ST-Link (SWIM)

```
TSDZ2 header          ST-Link
------------          --------
SWIM (data)  -------  SWIM
GND          -------  GND
5V / VDD     -------  (do NOT connect 3.3V — target powers itself)
RST          -------  RST (optional)
```

## Step 3 — Dump the stock firmware (backup first!)

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_backup.bin
```

## Step 4 — Flash OSF

```bash
# Program the OSF firmware (hex or bin)
stm8flash -c stlinkv2 -p stm8s105c6 -w TSDZ2_OSF.hex
```

## Step 5 — Configure via the OSEC / Java configurator

- Run the OSF Java configurator (or the OSEC build) to set your options:
  - battery voltage / cell count (e.g. 13S 48V), max current, wheel size,
  - speed limit = **unlimited** (OSF removes the hard cap),
  - assist levels, throttle mode.
- Flash the generated data memory (EEPROM) with the config.

## Step 6 — Verify

- Reconnect the display + battery, power on, confirm the display shows the OSF
  version and your settings.
- Bench-test the speed (wheel off ground) to confirm no limiter.

## Pitfalls

- **STM8 uses SWIM, not SWD** — `st-flash` won't work; use `stm8flash` or STVP.
- **Back up stock first** — OSF changes the EEPROM layout; you'll want the original
  to roll back.
- **Read protection** on STM8 (`ROP`) blocks read — the TSDZ2 is usually unlocked,
  but if `stm8flash -r` fails, ROP is set and you can't dump (flash may still work).

## Related

- [[02-Analysis/Notes/TSDZ2]]
- [[05-Tools/Gadgets/ST-Link]]
- [[05-Tools/Workflows/Firmware Extraction]]

## Tags

#workflow #tsdz2 #flashing #stlink #osf #ebike-firmware
