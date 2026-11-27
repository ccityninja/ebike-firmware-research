---
tags: [workflow, static-analysis, ghidra, ida, reverse-engineering]
date_created: "{{date}}"
---

# Workflow — Static Analysis (Ghidra / IDA)

**Goal:** Reverse the firmware image to locate the speed limiter, throttle map,
BMS handshake, and other patchable logic.

## Step 1 — Load the image correctly

- **Ghidra:** `File → Import → Raw Binary`. Set:
  - Language: `ARM → Cortex → little-endian` (STM32/GD32), or `STMicro → STM8`,
    or `Freescale → HCS12` (Brose).
  - Base address: `0x08000000` (STM32), `0x8000` (TSDZ2 OSF region), or per the
    brand note §4 memory map.
- Confirm the **vector table** looks sane: first word = initial SP (points into RAM),
  second word = reset handler (points into flash). If they don't, the base address
  is wrong.

## Step 2 — Find the interesting code

1. Run auto-analysis, then use **strings** to anchor:
   ```
   grep -iE "speed|limit|kmh|mph|throttle|amp|current|bms|battery|pass|unlock|uart|can" strings.txt
   ```
2. Cross-reference string XREFs to find the functions that use them.
3. Identify the **UART/CAN receive handler** (look for the baud-rate register write
   and interrupt vector). This is where protocol parsing lives.

## Step 3 — Locate the speed limiter

- Search for the known speed-limit constants (e.g. Bafang stores `0x09C4` = 2500 for
  25.0 km/h in the CAN speed object). Find the compare instruction that gates the
  speed value.
- The limiter is usually a `CMP` against a stored constant followed by a clamp or a
  flag that cuts motor power. Patch the constant or NOP the branch.

## Step 4 — Locate the BMS handshake

- Find the code that reads battery comms (SMBus/I2C or CAN). Look for the challenge
  buffer and the response computation (often an AES/HMAC or a simple checksum).
- If it's a rolling code, extract the key; if static, capture the constant response.

## Step 5 — Patch + re-checksum

- Apply the patch ([[00-Meta/Templates/Binary Patch|Binary Patch template]]).
- **Fix the checksum/CRC** — many controllers refuse to boot on a checksum mismatch.
  Locate the CRC routine and recompute, or find where it's checked and NOP it.
- Flash back ([[Workflows/Firmware Extraction]] tools) and bench-test.

## Tools

- Ghidra (free, [ghidra-sre.org](https://ghidra-sre.org/))
- IDA Pro / radare2 / Binary Ninja
- [[Tools/Scripts/binwalk-extractor]]

## Next

→ [[Workflows/Dynamic Analysis]]

## Tags

#workflow #static-analysis #ghidra #ida #reverse-engineering #ebike-firmware
