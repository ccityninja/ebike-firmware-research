---
tags: [workflow, firmware, extraction, dumping]
date_created: "{{date}}"
---

# Workflow — Firmware Extraction

**Goal:** Dump the firmware image from an e-bike MCU, then identify its structure.

## Step 1 — Choose the path by protection

| Situation | Path | Tool |
|-----------|------|------|
| STM32, SWD open (RDP=0) | SWD dump | [[Tools/Gadgets/ST-Link]] / [[Tools/Gadgets/OpenOCD]] |
| STM32, SWD locked (RDP=1) | UART ROM bootloader | [[Tools/Scripts/stm32-flasher]] |
| STM8 (TSDZ2/KT) | SWIM | [[Tools/Gadgets/ST-Link]] + `stm8flash` |
| STC15 (Bafang BBS) | vendor UART bootloader | Bafang note §7 |
| MC9S12 (Brose) | BDM | VVDI-Prog / X-Prog (Brose note §7) |
| VESC (STM32F4) | USB | VESC Tool / `dfu-util` |

## Step 2 — SWD dump (STM32, RDP=0)

```bash
st-info --probe                      # confirm chip ID + flash size
st-flash read dump.bin 0x08000000 0x10000
xxd dump.bin | head                  # sanity check (not all 0xFF)
```

Or via OpenOCD (handles more targets, connect-under-reset):

```bash
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "init; halt; dump_image dump.bin 0x08000000 0x10000; exit"
```

## Step 3 — STM8 dump (TSDZ2/KT)

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -r dump.bin
```

## Step 4 — Identify the image structure

```bash
binwalk -Me dump.bin                 # carve filesystems/compression
binwalk -E dump.bin                  # entropy → encrypted vs plaintext
strings -n 8 dump.bin > strings.txt  # strings for symbols/messages
```

## Step 5 — Load into a disassembler

- **Ghidra** (free): import raw binary → set language (ARM Cortex-M / STM8 / HCS12),
  base address `0x08000000` (STM32) or per the memory map in the brand note §4.
- **IDA Pro / radare2** alternatives.

## Pitfalls

- **RDP=1 blocks SWD read** — unlocking mass-erases (loses firmware). See
  [[Tools/Gadgets/OpenOCD]] for the RDP unlock caveat.
- **Bare-metal MCU firmware has no filesystem** — `binwalk` may find nothing; go
  straight to the disassembler at the correct load address.
- **Encrypted firmware** (Bosch/Shimano/Brose) — high entropy, no strings; requires
  the key or a glitch, not extraction alone.

## Next

→ [[Workflows/Static Analysis]]

## Tags

#workflow #firmware #extraction #dumping #ebike-firmware
