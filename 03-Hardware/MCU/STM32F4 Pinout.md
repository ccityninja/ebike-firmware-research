---
title: "STM32F4 Pinout"
status: draft
tags: [hardware, mcu, stm32f4, swd, pinout]
mcu: "STM32F4 (F405/F407/F411)"
core: "ARM Cortex-M4F"
debug_interface: "SWD / JTAG"
date_created: "2026-11-28"
related:
  - "[[05-Tools/Gadgets/ST-Link]]"
  - "[[05-Tools/Gadgets/OpenOCD]]"
  - "[[02-Analysis/Notes/VESC_Based]]"
---

# STM32F4 Pinout

**The Cortex-M4F workhorse — the MCU inside VESC-based controllers (and higher-end DIY drives).**

| Property | Value |
|---|---|
| Core | ARM Cortex-M4F (with FPU + DSP) |
| Flash | 512 KB–1 MB (F405/F407/F411) |
| Debug | **SWD** (JTAG optional) |
| Programmer | ST-Link / OpenOCD / st-flash |

## SWD wiring

```
STM32F4 target          ST-Link / OpenOCD
--------------          -----------------
SWDIO  (PA13)  ------   SWDIO
SWCLK  (PA14)  ------   SWCLK
GND             ------  GND
3V3             ------  3.3V
NRST            ------  NRST  (connect-under-reset if needed)
```

## Flash / dump

```bash
st-flash read dump.bin 0x08000000 0x100000   # 1MB (F407)
st-flash write firmware.bin 0x08000000

# OpenOCD target
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg
```

## e-bike relevance

- **VESC** (Vedder ESC) — the open-source FOC controller runs on STM32F405/F407. Fully open: source + firmware are public.
- **Higher-end DIY / performance controllers** — the F4 is the "more horsepower + FPU" option vs the F103.
- **VESC USB** — the VESC exposes a **native USB** port, so you often don't even need SWD (flash via the VESC Tool over USB).

## Notes

- **Fully open** — VESC is the reference open FOC target; no RDP, no signing ([[02-Analysis/Notes/VESC_Based]]).
- **FPU + DSP** — proper float FOC, unlike the STM32F103/STM8 fixed-point.
- **RDP exists** on locked F4 parts (rare in VESC, common in closed controllers) — glitch if locked ([[06-Docs/Standards/Fault Injection & Voltage Glitching]]).

## Related

- [[03-Hardware/MCU/STM32F103xB Pinout]] — the F1 sibling
- [[02-Analysis/Notes/VESC_Based]] — the target + FOC reference
- [[05-Tools/Gadgets/OpenOCD]] — the debug/flash server

## Tags

#hardware #mcu #stm32f4 #cortex-m4 #swd #vesc #pinout #ebike-firmware
