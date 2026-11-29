---
title: "Workflow — Firmware Extraction"
status: draft
tags: [workflow, firmware, extraction, dumping]
date_created: "2026-11-28"
related:
  - "[[05-Tools/Workflows/Static Analysis]]"
  - "[[05-Tools/Gadgets/ST-Link]]"
  - "[[05-Tools/Gadgets/OpenOCD]]"
  - "[[05-Tools/Scripts/stm32-flasher]]"
---

# Workflow — Firmware Extraction

**Goal:** Dump the firmware image from an e-bike MCU, then identify its structure so it can be reversed.

> **The method in one sentence.** Pick the extraction path by the chip's protection state and the debug interface available, dump the image, then confirm it's *real* (not blank, not encrypted) before loading it into a disassembler.

---

## Step 0 — Identify the chip first

Read the marking off the MCU before attempting anything. The extraction path forks entirely on this:

| MCU | Debug interface | Dump tool | Brands |
|---|---|---|---|
| STM32F1xx/F3xx/F4xx | SWD | [[05-Tools/Gadgets/ST-Link]] / [[05-Tools/Gadgets/OpenOCD]] | Bafang, Ananda, ASI, VESC |
| STM8S105/S207 | SWIM | ST-Link + `stm8flash` | TSDZ2, KT |
| STC15/STC8 (8051) | vendor UART bootloader | vendor ISP tool | Bafang BBS (older) |
| MC9S12X (HCS12) | BDM | VVDI-Prog / X-Prog | Brose |
| Renesas M37512 (6502) | parallel/ISP | TL866/MiniPro | Panasonic classic |
| nRF52840 (BLE) | SWD | J-Link | BLE bridges (BluOsec, Bafang BLE) |

**If the chip is unreadable (marking scratched/potted),** photograph it, and continuity-trace the debug pads to known pinouts using the datasheet for the *suspected* part — but don't guess the dump tool, you'll damage nothing but waste time.

---

## Step 1 — Choose the path by protection

The same chip dumps differently depending on **readout protection** (RDP on STM32, ROP on nRF52):

| Situation | Path |
|---|---|
| SWD open (RDP=0) | SWD dump directly |
| SWD locked (RDP=1) | UART/DFU ROM bootloader (STM32) — *may* be gated too |
| No debug interface exposed | find UART bootloader / vendor ISP |
| RDP=1 + bootloader also locked | glitch / fault injection ([[02-Analysis/Notes/Brose]] §7) |
| Encrypted firmware (Bosch/Shimano) | extraction is only step one; you also need the *key* |

---

## Step 2 — SWD dump (STM32, RDP=0)

```bash
# Confirm the chip + flash size first — never dump blind
st-info --probe
#   Found 1 stlink programmers
#    serial: ...
#    chipid: 0x0410   (STM32F1 medium-density)
#    flash:  0x10000  (64 KB)

st-flash read dump.bin 0x08000000 0x10000
xxd dump.bin | head -20   # sanity: vector table should show a plausible SP + reset vector
```

Or OpenOCD, which handles more targets and lets you connect-under-reset (avoids a watchdog firing mid-dump):

```bash
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "init; reset halt; dump_image dump.bin 0x08000000 0x10000; shutdown"
```

**Verify it's not blank:** a real image has a valid vector table (first word = initial SP pointing into RAM, second = reset handler pointing into flash) and non-uniform bytes. All `0xFF` or all `0x00` = wrong base address, wrong flash size, or a readout-protected read that silently returned garbage.

---

## Step 3 — STM8 dump (TSDZ2/KT)

```bash
# TSDZ2 / KT S06S (STM8S105C6)
stm8flash -c stlinkv2 -p stm8s105c6 -r dump_flash.bin
stm8flash -c stlinkv2 -p stm8s105c6 -r dump_eeprom.bin -s eeprom   # the parameter block lives here

# KT S12S (STM8S208RB)
stm8flash -c stlinkv2 -p stm8s208rb -r s12s_flash.bin
```

**The EEPROM is as important as flash** on STM8 e-bike controllers — the user parameters (P1–P5, assist table) live in EEPROM, and they're often the *actual* derestriction target, not the flash.

---

## Step 4 — Identify the image structure

```bash
binwalk -Me dump.bin                 # carve filesystems/compression (rare on bare-metal)
binwalk -E dump.bin                  # entropy plot → encrypted vs plaintext
strings -n 8 dump.bin > strings.txt  # strings for symbols/messages/vendor text
```

**Reading the entropy output is the key decision:**
- **Low, flat entropy** → plaintext firmware, proceed to disassembly.
- **High entropy (~1.0) throughout** → **encrypted or compressed**. This is the Bosch/Shimano/Brose case — you need the decryption key (from the bootloader or a glitch), not just the image.

---

## Step 5 — Load into a disassembler

- **Ghidra** (free): `File → Import → Raw Binary`. Set:
  - Language: `ARM → Cortex → little-endian` (STM32/GD32), `STMicro → STM8`, `Freescale → HCS12` (Brose), `6502` (Panasonic M37512).
  - Base address: `0x08000000` (STM32), `0x8000` (TSDZ2 OSF), or per the memory map in the brand note §4.
- **IDA Pro / Binary Ninja / radare2** alternatives (IDA is better for the STM8/HCS12 oddities).

**The base address is the #1 thing that makes disassembly succeed or fail.** Wrong base → the vector table looks like garbage → every XREF is wrong. Confirm it against the datasheet's memory map for the specific part.

---

## Pitfalls

- **RDP=1 blocks SWD read, and *unlocking* mass-erases the flash** (STM32 Level 1 → the unlock sequence wipes everything). So unlocking loses the very firmware you want. This is why you go for the UART bootloader or glitching *before* ever issuing an unlock. See [[05-Tools/Gadgets/OpenOCD]].
- **Bare-metal firmware has no filesystem** — `binwalk -Me` often finds nothing. That's expected; go straight to the disassembler.
- **Connect-under-reset matters** — a running controller with an active watchdog will reset mid-dump and corrupt the read. `reset halt` in OpenOCD holds the core.
- **Silent RDP garbage** — some locked STM32s return `0x00`/`0xFF` on read *without erroring*. The `xxd` sanity check catches this; never trust a dump you haven't eyeballed.
- **EEPROM vs flash confusion** — on STM8, dumping only flash misses the parameters. Dump both.

---

## Next

- [[05-Tools/Workflows/Static Analysis]] — find the speed limiter, throttle map, handshake in the image
- [[05-Tools/Workflows/Dynamic Analysis]] — confirm with a live debugger
- [[05-Tools/Scripts/stm32-flasher]] — the UART/DFU fallback path

## Tags

#workflow #firmware #extraction #dumping #ebike-firmware
