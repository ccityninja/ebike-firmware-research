---
title: "GD32F303 Pinout"
status: draft
tags: [hardware, mcu, gd32, swd, pinout]
mcu: "GD32F303"
core: "ARM Cortex-M4F"
debug_interface: "SWD / JTAG"
date_created: "2026-11-28"
related:
  - "[[05-Tools/Gadgets/ST-Link]]"
  - "[[05-Tools/Gadgets/OpenOCD]]"
  - "[[02-Analysis/Notes/Bafang]]"
---

# GD32F303 Pinout

**The GigaDevice Cortex-M4F — the cheap STM32F303 clone used in Bafang and many generic controllers.**

| Property | Value |
|---|---|
| Core | ARM Cortex-M4F (with FPU) |
| Flash | 256 KB |
| Debug | **SWD** (JTAG optional) |
| Programmer | ST-Link/OpenOCD (works, GD32 is STM32-pin-compatible) |

## SWD wiring

```
GD32F303 target        ST-Link / OpenOCD
----------------       -----------------
SWDIO  (PA13)  ------  SWDIO
SWCLK  (PA14)  ------  SWCLK
GND             ------  GND
3V3             ------  3.3V  (optional)
NRST            ------  NRST  (connect-under-reset if needed)
```

## OpenOCD (GD32 needs the right target)

```bash
# GD32F30x is STM32F30x-compatible; use a GD32 or STM32F3 target
openocd -f interface/stlink.cfg -f target/stm32f3x.cfg
# then
arm-none-eabi-gdb -ex "target remote :3333" -ex "monitor reset halt"
```

## Flash / dump

```bash
st-flash read dump.bin 0x08000000 0x40000   # 256KB flash
st-flash write firmware.bin 0x08000000
```

## e-bike relevance

- **Bafang** (BBSxx clones + newer) — the GD32F303 is the budget STM32F303 used when cost matters.
- **Generic controllers** — pin-compatible drop-in, so the STM32 SWD workflow just works.

## Notes

- **Pin-compatible with STM32F303** — treat it as an STM32F303 for wiring and OpenOCD.
- **RDP exists** (GD32 has its own readout protection) — locked units need glitch or the vendor bootloader.
- **Has FPU** — FOC runs in float here (unlike the STM8 fixed-point).

## Related

- [[03-Hardware/MCU/STM32F103xB Pinout]] — the F1 sibling
- [[05-Tools/Gadgets/OpenOCD]] — the debug/flash server
- [[02-Analysis/Notes/Bafang]]

## Tags

#hardware #mcu #gd32 #swd #cortex-m4 #pinout #ebike-firmware
