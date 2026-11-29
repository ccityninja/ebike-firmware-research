---
title: "stm32flash"
status: draft
tags: [tool, cheatsheet, reference, firmware, stm32, extraction]
tool_name: "stm32flash"
category: "Flashing / Extraction"
platform: "Linux"
install: "sudo apt install stm32flash"
docs: "https://manpages.debian.org/stm32flash"
---

# stm32flash

**Category:** Flashing / Extraction | **Platform:** Linux
**Install:** `sudo apt install stm32flash`
**Docs:** https://manpages.debian.org/stm32flash

`stm32flash` talks to the STM32 **ROM bootloader** over UART (USART1, PA9/PA10) — the
path you use when SWD is disabled/locked. Enter the bootloader by holding **BOOT0 high**
while resetting, then flash/dump over a USB-UART adapter.

## Quick Reference

| Task | Command |
|------|---------|
| Read flash to file | `stm32flash -r dump.bin /dev/ttyUSB0` |
| Write firmware | `stm32flash -w fw.bin /dev/ttyUSB0` |
| Erase | `stm32flash -e 0 /dev/ttyUSB0` |
| Show device info | `stm32flash /dev/ttyUSB0` |
| Start at offset | `stm32flash -S 0x08000000 -w fw.bin /dev/ttyUSB0` |
| GPIO boot0 toggle | `stm32flash -b /dev/ttyUSB0` (needs boot0 wired) |

## Common Flags

| Flag | Description |
|------|-------------|
| `-r <file>` | Read flash |
| `-w <file>` | Write flash |
| `-e <n>` | Erase (0 = mass erase) |
| `-S <addr>` | Start address (default 0x08000000) |
| `-b` | Toggle BOOT0 via GPIO (needs RTS/DTR wiring) |
| `-g <addr>` | Go/execute after write |
| `-v` | Verify |

## Wiring (UART bootloader)

```
STM32 (USART1)          USB-UART (3.3V)
--------------          ----------------
PA9  (TX)  -----------  RX
PA10 (RX)  -----------  TX
GND         -----------  GND
BOOT0  ---> hold HIGH during reset/power-on
NRST   ---> pulse LOW to enter bootloader
```

> **BOOT0:** tie BOOT0 to 3.3V, reset the chip → ROM bootloader runs, waiting on USART1.

## Workflow Examples

### Example 1: Dump a locked-controller firmware via UART bootloader

```bash
# hold BOOT0 high, reset, then:
stm32flash /dev/ttyUSB0          # confirm "Device ID: 0x410 (STM32F103...)"
stm32flash -r dump.bin /dev/ttyUSB0
```

### Example 2: Flash over UART

```bash
stm32flash -w osf.bin -S 0x08000000 -v -g 0x08000000 /dev/ttyUSB0
```

## Tips & Gotchas

- **RDP still blocks UART read.** The ROM bootloader also respects read protection —
  if RDP1 is set, `-r` returns garbage/refuses. UART bootloader is a *programming* path,
  not a protection bypass.
- **3.3V logic only.** Use a 3.3V USB-UART (CP2102/CH340/FTDI set to 3.3V). Don't feed 5V.
- **Auto-baud:** the STM32 ROM bootloader auto-detects baud on the first byte (0x7F sync).

## Related Notes

- [[05-Tools/Gadgets/ST-Link]]
- [[05-Tools/Gadgets/OpenOCD]]
- [[03-Hardware/MCU/STM32F103xB Pinout]]

## Tags

#tool #stm32 #flashing #uart #bootloader #cheatsheet
