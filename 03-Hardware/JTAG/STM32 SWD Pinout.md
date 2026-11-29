---
title: "STM32 SWD Pinout (Debug Interface)"
status: draft
tags: [hardware, jtag, swd, stm32, debug]
mcu_part: "STM32 (all families)"
package: "LQFP/QFN"
date_created: "2026-11-28"
---

# STM32 SWD Pinout (Debug Interface)

**Part:** All STM32F1/F3/F4/G4/H7 | **Interface:** SWD (Serial Wire Debug)

## SWD pins

| Signal | STM32 pin (F1/F3/F4 common) | Function |
|--------|------------------------------|----------|
| SWDIO | PA13 | bidirectional data |
| SWCLK | PA14 | clock |
| SWO (optional) | PB3 | trace output (for printf/ITM) |
| NRST | NRST | reset |
| GND | VSS | ground |
| VCC (sense) | VDD | 3.3V |

## Wiring to ST-Link

```
STM32 (PA13/PA14)              ST-Link (20-pin or 4-pin)
-----------------              -----------------------
PA13 (SWDIO)   --------------  SWDIO (pin 7)
PA14 (SWCLK)   --------------  SWCLK (pin 9)
NRST           --------------  NRST  (pin 15, optional)
GND            --------------  GND   (pin 4/6/8/10...)
3.3V           --------------  3.3V  (pin 1, only if unpowered)
```

## Finding SWD on an e-bike PCB

- Look for an unpopulated 4/5-pin header or a row of test points labelled
  `SWD`, `SWDIO`, `SWCLK`, `DIO`, `CLK`, `GND`, `3V3`.
- If unlabelled, continuity-test candidate pads to the MCU: PA13/PA14 per the
  datasheet pin map (the two pins adjacent to the boot/BOOT0 pin).
- Bafang M500/M600, TSDZ2, VOTOL and most STM32-based controllers expose SWD
  (often with the header unpopulated).

## Read protection (RDP)

STM32 option bytes set **RDP level 1** to block SWD read. `st-info --probe` will show the
chip ID but `st-flash read` fails/returns garbage. Unlock = mass erase (destroys
firmware). See [[05-Tools/Gadgets/OpenOCD]] and [[05-Tools/Gadgets/ST-Link]].

## Related Notes

- [[05-Tools/Gadgets/ST-Link]]
- [[05-Tools/Gadgets/OpenOCD]]
- [[03-Hardware/MCU/STM32F103xB Pinout]]

## Tags

#hardware #jtag #swd #stm32 #debug #pinout
