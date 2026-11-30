---
title: First Flashing Session — TSDZ2 Step-by-Step
type: workflow
tags: [workflow, hands-on, flash, tsdz2, stm8flash, st-link, beginner]
date_created: "2026-12-01"
---

# 🔌 First Flashing Session — TSDZ2, Step-by-Step

> **You've read the guides. Now you actually do it.** This is the end-to-end
> recipe for your first ever firmware flash, using the **TSDZ2** motor because
> it's the cheapest, most-documented entry point. Follow it top to bottom.
>
> **What you'll end up with:** your own copy of the motor's current firmware
> dumped to a file, then the open-source OSF loaded in its place.

---

## 0. What you need (the shopping list)

| Item | What it is | ~Cost |
|---|---|---|
| **TSDZ2 motor** | The motor itself (any 36 V / 48 V variant) | — |
| **ST-Link V2 clone** | The programmer dongle (looks like a USB stick) | ~$3 |
| **Jumper wires** | Female-to-female Dupont wires | ~$2 |
| **A Linux computer** | Or Windows with the toolchain | — |

> TSDZ2 is programmed over **SWIM** (not SWD) — that's why the ST-Link is the
> right tool, and why you use the **speed-sensor plug** wiring rather than
> soldering the controller directly.

---

## 1. Install the flashing tool

`stm8flash` is the free tool that talks to the STM8 chip inside the TSDZ2.

```bash
# Linux (Debian/Ubuntu)
sudo apt update && sudo apt install -y stm8flash git

# or build from source if not packaged:
# git clone https://github.com/vdudouyt/stm8flash && cd stm8flash && make
```

Check it's there:

```bash
stm8flash --version   # should print a version, not "command not found"
```

---

## 2. Wire the ST-Link to the motor

The TSDZ2 exposes its programming pins on the **speed-sensor plug**. The
wiring is the part most people get wrong, so go slowly:

| ST-Link pin | TSDZ2 speed-sensor plug |
|---|---|
| `SWIM` | SWIM data |
| `GND` | Ground |
| `RST` (reset) | Reset |
| `3.3V` | *(do **not** connect VCC — the motor is self-powered or left off)* |

> ⚠️ **Do not connect 5 V / VCC to the motor's power rail.** The ST-Link only
> needs SWIM + GND + RST. Full pinout and photos: [[03-Hardware/MCU/STM8S105 S207 Pinout]]

---

## 3. Dump the current firmware FIRST (safety net)

**Always** back up what's on the chip before you write anything. If the flash
goes wrong, this dump is how you restore the original.

```bash
# Read the flash and write it to a file
stm8flash -c stlinkv2 -p stm8s105c6 -r tsdz2_stock_dump.bin
```

If it worked, you'll see a progress bar and `tsdz2_stock_dump.bin` will be a
few KB (not zero bytes). **Check it's real:**

```bash
ls -la tsdz2_stock_dump.bin   # should be > 0 bytes
```

> If the read fails with a "cannot connect" or "SWIM error", re-check the
> wiring — 90% of failures are SWIM/GND swapped or a loose jumper.

---

## 4. Get the open-source firmware (OSF)

The actively-maintained fork has pre-built releases:

```bash
# Clone the OSF repo (this has the source; pre-built .hex/.s19 in releases)
git clone https://github.com/emmebrusa/TSDZ2-Smart-EBike-1
```

Or download a **release** directly from:
https://github.com/emmebrusa/TSDZ2-Smart-EBike-1/releases

> ⚠️ **Match the display.** The OSF comes in variants for different displays
> (VLCD5 / VLCD6 / XH18 / 860C). Flash the one that matches *your* display —
> the motor firmware and display firmware versions must agree.

---

## 5. Flash OSF to the motor

```bash
# Write the OSF .s19/.hex to the motor
stm8flash -c stlinkv2 -p stm8s105c6 -w path/to/osf_firmware.s19
```

Wait for the write to finish **completely** — don't unplug mid-write or you can
brick the chip (the dump in step 3 is your recovery).

---

## 6. Flash the display too

The TSDZ2 OSF *also* requires flashing the display (KT-LCD3 or other). The
display build instructions are here:

- https://github.com/OpenSourceEBike/TSDZ2_wiki/wiki/How-to-install-the-Flexible-OpenSource-firmware

Both motor **and** display must be flashed, or they won't talk to each other.

---

## 7. Verify it worked

1. Power the bike on.
2. The display should show the OSF startup (different from stock).
3. Ride gently at first — check assist levels and torque response.
4. If anything's wrong, restore from `tsdz2_stock_dump.bin`:

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -w tsdz2_stock_dump.bin
```

---

## If something breaks (recovery)

| Problem | Likely cause | Fix |
|---|---|---|
| `SWIM error` / no connect | Wires swapped or loose | Re-check SWIM/GND/RST, reseat jumpers |
| Write fails halfway | Bad contact / power dip | Re-seat, retry — chip usually still fine |
| Motor dead after flash | Wrong display firmware | Re-flash matching motor+display pair |
| Want to go back | — | Restore the stock dump (step 7) |

---

## Related

- [[02-Analysis/Notes/TSDZ2]] — full TSDZ2 reference (all the detail)
- [[05-Tools/Workflows/TSDZ2 Firmware Flash via STLINK]] — the workflow note
- [[Flashable Firmware Index]] — other firmware you can flash the same way
- [[00-Meta/MOCs/Tools Index]] — all the gear + tools
- [[Limits — What You Can and Can't Do]] — what TSDZ2 can/can't do

---

## Tags

#workflow #hands-on #flash #tsdz2 #stm8flash #st-link #beginner #first-flash
