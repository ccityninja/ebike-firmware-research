---
title: "Workflow — Static Analysis (Ghidra / IDA)"
status: draft
tags: [workflow, static-analysis, ghidra, ida, reverse-engineering]
date_created: "2026-11-28"
related:
  - "[[05-Tools/Workflows/Firmware Extraction]]"
  - "[[05-Tools/Workflows/Dynamic Analysis]]"
  - "[[05-Tools/Scripts/binwalk-extractor]]"
---

# Workflow — Static Analysis (Ghidra / IDA)

**Goal:** Reverse the firmware image to locate the speed limiter, throttle map, BMS handshake, and other patchable logic.

> **The method in one sentence.** Load the image at the correct base address, anchor on strings and the vector table to find the comms handlers, trace those to the limiter and handshake logic, patch, and re-checksum.

---

## Step 1 — Load the image correctly

- **Ghidra:** `File → Import → Raw Binary`. Set:
  - **Language:** `ARM → Cortex → little-endian` (STM32/GD32), `STMicro → STM8`, `Freescale → HCS12` (Brose), `6502` (Panasonic M37512).
  - **Base address:** `0x08000000` (STM32 flash), `0x8000` (TSDZ2 OSF), or per the brand note §4 memory map.
- **Confirm the vector table is sane** — this is the base-address check:

```
Vector table (STM32, little-endian, at base):
  +0x00  initial SP   → should point into the top of RAM (e.g. 0x20005000)
  +0x04  reset vector → should point into flash (e.g. 0x08000101, thumb bit set)
```

If the first word doesn't point into RAM or the second into flash, the **base address or the language is wrong** — fix it before doing any analysis, or every XREF will be garbage.

---

## Step 2 — Anchor on strings to find the interesting code

```bash
# From the Firmware Extraction step, strings.txt already exists
grep -iE "speed|limit|kmh|mph|throttle|amp|current|bms|battery|pass|unlock|uart|can|error|fault" strings.txt
```

1. In Ghidra, **search for those strings**, then **XREF** each to the functions that reference them.
2. Identify the **comms receive handlers** — the UART/CAN interrupt service routines. Find them by:
   - the **baud-rate register write** (a specific magic constant for the baud),
   - the **interrupt vector** entry pointing at the handler.
3. The comms handlers are where protocol parsing lives — and parsing is where the handshake and the speed-limit command both terminate.

**Why strings first:** bare-metal firmware has no symbols. The strings (debug messages, error names, "SPEED", "LIMIT", vendor text) are your only free anchor points. Find them, XREF them, and the surrounding code is yours.

---

## Step 3 — Locate the speed limiter

- **Known-constant search:** many limiters compare against a stored constant. Bafang stores `0x09C4` (= 2500, for 25.0 km/h) in the CAN speed object — search for that immediate value, or the *scaled* form, and you'll land on the compare.
- **The pattern to look for:** a `CMP` (compare) of the computed speed against a constant, followed by a **clamp** (saturate) or a **branch that cuts power** (clears the PWM enable flag). The limiter is that compare + branch.
- **Patch options:**
  1. Rewrite the constant to a higher value (cleanest, survives if it's also the display ceiling),
  2. NOP the branch that enforces the cut (more fragile, may leave a dangling check),
  3. Patch the *scaling* (pole pairs / wheel circumference) so reported speed under-reads — the "legal-looking" approach, see [[02-Analysis/Notes/KT_Generic]] §8.1.

---

## Step 4 — Locate the BMS handshake

- Find the code that **reads battery comms** (SMBus/I²C reads, or CAN battery frames). The read handler is where the challenge arrives and the response leaves.
- Look for the **crypto**: search the binary for the constants —
  - **AES S-box:** the 256-byte table starting `63 7C 77 7B F2 6B 6F C5 ...`
  - **SHA-1:** the four round constants `0x5A827999 0x6ED9EBA1 0x8F1BBCDC 0xCA62C1D6`
  - **CRC-16/CRC-8:** the polynomial in a lookup-table generator
- **Classify it:**
  - **Static/checksum** (CRC or fixed response) → capture the constant response, no key needed.
  - **Keyed** (AES/HMAC) → the key is a high-entropy 16/20-byte region near the crypto routine. **Extract it** and reimplement on an emulator ([[06-Docs/Standards/BMS Handshake Elimination]] §7).

---

## Step 5 — Patch + re-checksum (the part that bricks people)

1. Apply the patch ([[00-Meta/Templates/Binary Patch]]).
2. **Fix the checksum/CRC.** Many controllers verify their own flash at boot and refuse to run on a mismatch. Two options:
   - **Recompute** the CRC over the patched image (find the CRC routine, run it on the file),
   - **NOP the check** (find where the bootloader calls the verify routine and disable it — riskier, but works when the CRC algorithm is unknown).
3. **Flash back** ([[05-Tools/Workflows/Firmware Extraction]] tools) and bench-test.

**The checksum is the #1 silent failure.** A patch that looks perfect but bricks the unit on next boot is almost always a missed CRC/checksum. Budget for finding the verify routine — it's not optional.

---

## Worked reference points

- **Bafang** (`[[02-Analysis/Notes/Bafang]]` §8) — the `0x09C4` speed constant and where it lives.
- **TSDZ2** (`[[02-Analysis/Notes/TSDZ2]]` §8) — the OSF memory layout (`0x8000`) and the parameter block.
- **Panasonic** (`[[02-Analysis/Notes/Panasonic]]` §7) — the HMAC-SHA1 key-in-flash case.
- **Brose** (`[[02-Analysis/Notes/Brose]]` §7) — encrypted firmware + RDP, where extraction alone isn't enough.

---

## Tools

- **Ghidra** (free, [ghidra-sre.org](https://ghidra-sre.org/)) — primary
- **IDA Pro** — better STM8/HCS12 handling, scripting
- **Binary Ninja / radare2 / rizin** — alternatives
- [[05-Tools/Scripts/binwalk-extractor]] — image structure/entropy

## Next

- [[05-Tools/Workflows/Dynamic Analysis]] — confirm the patch with a live debugger

## Tags

#workflow #static-analysis #ghidra #ida #reverse-engineering #ebike-firmware
