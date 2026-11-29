---
title: "ST-Link"
status: draft
tags: [tool, cheatsheet, reference, flashing, stm32]
tool_name: "ST-Link"
category: "Flashing / Debugging"
platform: "Linux / Windows"
install: "sudo apt install stlink-tools"
repo: "https://github.com/stlink-org/stlink"
docs: "https://github.com/stlink-org/stlink/wiki"
---

# ST-Link

**Category:** Flashing / Debugging | **Platform:** Linux / Windows
**Install:** `sudo apt install stlink-tools` (or build from https://github.com/stlink-org/stlink)
**Repo:** https://github.com/stlink-org/stlink
**Docs:** https://github.com/stlink-org/stlink/wiki

ST-Link is the standard SWD/JTAG programmer for STM32 MCUs. Nearly every e-bike
controller using an STM32 (Bafang, TSDZ2, VOTOL, many generic controllers, VESC)
can be read/flashed via its SWD pins with an ST-Link/v2 (clone ~$5) or ST-Link/v3.

## Quick Reference

| Task | Command |
|------|---------|
| List connected programmers | `st-info --probe` |
| Read full flash to file | `st-flash read firmware.bin 0x08000000 0x10000` |
| Write firmware to flash | `st-flash write firmware.bin 0x08000000` |
| Erase flash | `st-flash erase` |
| Check MCU ID / read protection | `st-info --probe` (shows `flash` and `sram` sizes) |
| Interactive GDB debug | `st-util` (then `arm-none-eabi-gdb` connect) |

## Common Flags

| Flag | Description |
|------|-------------|
| `st-flash read <file> <addr> <size>` | Dump flash from `addr` for `size` bytes |
| `st-flash write <file> <addr>` | Program `file` at `addr` |
| `st-flash erase` | Mass-erase the device |
| `st-info --probe` | Identify device, flash/sram size, serial |
| `st-info --chipid` | Print 16-bit chip ID |
| `st-util -p 4242` | Start GDB server on TCP 4242 |
| `st-flash --reset` | Reset target after operation |

## Wiring (SWD, 4-wire minimum)

```
STM32 target              ST-Link (v2 clone)
-------------             ------------------
SWDIO  (PA13)  ----------  SWDIO
SWCLK  (PA14)  ----------  SWCLK
GND            ----------  GND
3V3            ----------  3.3V  (optional if target self-powered)
(optional RST) ----------  NRST  (for connect-under-reset)
```

> **Tip:** On many e-bike controllers the SWD pads are unpopulated test points or a
> small 4/5-pin header labelled `SWD`/`JTAG`. Solder a header or use pogo pins.

## Workflow Examples

### Example 1: Dump a Bafang/TSDZ2 STM32 firmware (read protection OFF)

```bash
# 1. Verify the programmer sees the chip
st-info --probe
#   Found 1 stlink programmers
#    serial: ... flash: 65536 (pagesize: 1024) sram: 20480 ...
#    chipid: 0x0410  descr: F1 Medium-density

# 2. Read the entire flash (example: 64KB F1 medium-density)
st-flash read dump.bin 0x08000000 0x10000

# 3. Confirm it's not all 0xFF/0x00 (i.e. actually read something)
xxd dump.bin | head
```

### Example 2: Flash the TSDZ2 open-source firmware (OSF)

```bash
# OSF hex is at address 0x8000 (bootloader occupies 0x8000-0x9FFF)
st-flash --reset write TSDZ2_OSF.hex
# or raw bin at correct base
st-flash --reset write osf.bin 0x8000
```

### Example 3: Unlock read protection (RDP) — destructive, mass-erases

```bash
# OpenOCD approach (st-flash has no direct RDP command)
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "init; halt; stm32f1x unlock 0; reset halt; exit"
# NOTE: unlocking to level 0 ERASES the whole flash. Dump is impossible if RDP1 set.
```

## Tips & Gotchas

- **Read protection (RDP level 1)** is common on Bafang/Bosch/Shimano — `st-flash read`
  returns garbage or fails. You cannot dump a protected chip without fault-injection
  (voltage glitching) or an exploit; RDP1 → level 0 unlock mass-erases first.
- **Connect-under-reset:** if the target holds SWD pins as GPIO and won't respond, tie
  NRST and use `st-flash`/OpenOCD `connect_assert_srst`.
- **3.3V only.** Do not feed 5V. If target is self-powered, leave the 3V3 line floating.
- **Clone reliability:** genuine ST-Link/v2 is more reliable at high SWD speeds; set
  `adapter speed 480` kHz in OpenOCD for flaky clones.
- **SWIM (STM8) — genuine only:** the genuine ST-Link/V2 supports STM8 **SWIM** (for
  TSDZ2/KT's STM8S105/208 via `stm8flash`), but **most clones do not wire the SWIM pin**.
  If `stm8flash -c stlinkv2` fails to see an STM8 target, it's almost always a clone
  without SWIM. Use a genuine ST-Link/V2 (or a dedicated STM8 SWIM programmer) for STM8 work.
- **Boot0 pin:** to enter the STM32 ROM bootloader (UART/USB DFU) hold BOOT0 high on reset;
  useful when SWD is disabled.

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[05-Tools/Workflows/TSDZ2 Firmware Flash via STLINK]]
- [[03-Hardware/JTAG/STM32 SWD Pinout]]

## Tags

#tool #flashing #stm32 #swd #cheatsheet
