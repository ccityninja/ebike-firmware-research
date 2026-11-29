---
title: "OpenOCD Config: STM32F103 (Bafang BBS02/BBSHD, Tongsheng TSDZ2)"
status: draft
tags: [tool, config, openocd]
target: "STM32F103 (BBS02/BBSHD/TSDZ2)"
interface: "ST-Link V2/V3"
date_created: "2026-11-28"
related:
  - "[[05-Tools/Gadgets/OpenOCD]]"
  - "[[05-Tools/Gadgets/ST-Link]]"
  - "[[03-Hardware/MCU/STM32F103xB Pinout]]"
---

# OpenOCD Config: STM32F103 (Bafang BBS02/BBSHD, Tongsheng TSDZ2)

**A complete working `stm32f1x_stlink.cfg` plus the flash/option-byte command set and the BBS02 memory map.**

## stm32f1x_stlink.cfg

```tcl
# OpenOCD config for STM32F103 via ST-Link
# Usage: openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
#          -c "program firmware.bin 0x08000000 verify reset exit"

# interface/stlink.cfg:
adapter driver stlink
transport select hla_swd
stlink_version auto
adapter speed 1800

# target/stm32f1x.cfg:
set CHIPNAME stm32f1x
set ENDIAN little

jtag newtap $CHIPNAME cpu -irlen 4 -expected-id 0x3ba00477

target create $CHIPNAME.cpu cortex_m -endian $ENDIAN -chain-position $CHIPNAME.cpu
$CHIPNAME.cpu configure -event reset-init {
    flash probe 0
}

flash bank $CHIPNAME.flash stm32f1x 0x08000000 0 0 0 $CHIPNAME.cpu
```

## Flash commands

```bash
# Program firmware (application at 0x08004000 for BBS02/BBSHD)
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "program bbs02_firmware.bin 0x08004000 verify reset exit"

# Program full flash (including bootloader)
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "program full_dump.bin 0x08000000 verify reset exit"

# Read flash (dump)
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "dump_image dump.bin 0x08000000 0x20000; shutdown"

# Verify only
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "verify_image firmware.bin 0x08004000; shutdown"

# Erase (mass erase = unlocks RDP1)
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "stm32f1x mass_erase 0; shutdown"
```

## STM32F103 memory map (BBS02/BBSHD)

| Region | Address | Size | Notes |
|--------|---------|------|-------|
| Flash | 0x08000000 | 128 KB | main flash |
| Bootloader | 0x08000000 | 8–16 KB | custom/factory |
| Application | 0x08004000 | ~112 KB | main firmware |
| Config/Cal | 0x0801C000 | 16 KB | parameters |
| SRAM | 0x20000000 | 20 KB | runtime |
| System Memory | 0x1FFFF000 | 2 KB | factory bootloader |
| Option Bytes | 0x1FFFF800 | 16 B | RDP, WRP, USER |

## Option bytes (RDP / WRP)

```bash
# Read option bytes
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "stm32f1x read_option_bytes 0; shutdown"

# Write option bytes (BE CAREFUL)
# RDP Level 0: 0xAA
# RDP Level 1: 0x55 (or 0x00 on some)
# RDP Level 2: 0xCC (IRREVERSIBLE)
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "stm32f1x write_option_bytes 0 0xAA 0xFF 0xFF 0xFF; shutdown"
```

> **RDP levels:** Level 0 = no protection (default for BBS02/BBSHD/TSDZ2). Level 1 = read protection (no debug read). Level 2 = full protection (no debug, irreversible without mass erase). See [[06-Docs/Standards/Fault Injection & Voltage Glitching]] for when RDP is set.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Unable to match requested speed" | lower adapter speed: `adapter speed 400` |
| "Target not halted" | add `-c "reset halt"` before program |
| "Flash write failed" | check RDP level, try mass erase first |
| "Verify failed" | flash may have bad sectors, try different offset |
| ST-Link not found | `lsusb` → check ID 0483:3748, update ST-Link firmware |

## Related

- [[05-Tools/Gadgets/OpenOCD]] — the general OpenOCD workflow
- [[05-Tools/Gadgets/ST-Link]] — the programmer + the SWIM/clone gotcha
- [[03-Hardware/MCU/STM32F103xB Pinout]] — the pinout
- [[02-Analysis/Notes/Bafang]] / [[02-Analysis/Notes/TSDZ2]] — the targets

## Tags

#tool #config #openocd #stm32f103 #stlink #bbs02 #bbshd #tsdz2 #ebike-firmware
