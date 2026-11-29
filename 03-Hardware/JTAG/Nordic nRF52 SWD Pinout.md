---
title: "Nordic nRF52 SWD Pinout"
status: draft
tags: [hardware, jtag, nordic, nrf52, swd]
mcu_part: "nRF52 (nRF52832/52840)"
package: "QFN48/aQFN73"
date_created: "2026-11-28"
---

# Nordic nRF52 SWD Pinout

**Part:** nRF52832 / nRF52840 | **Interface:** SWD

## SWD pins

| Signal | nRF52 pin | Function |
|--------|-----------|----------|
| SWDIO | P0.20 (nRF52840) / SWDIO pad | data |
| SWCLK | P0.18 (nRF52840) / SWDCLK pad | clock |
| GND | VSS | ground |
| VDD | VDD | 3.3V |

## Programming with J-Link / ST-Link (via OpenOCD)

```bash
openocd -f interface/stlink.cfg -f target/nrf52.cfg \
  -c "init; halt; nrf5 mass_erase; program fw.hex verify reset exit"
```

## APPROTECT (protection)

Nordic chips have **APPROTECT**, which permanently (or via firmware) locks debug
access. Once set, SWD is dead unless the firmware exposes a "readback protection"
disable sequence. If APPROTECT is set you cannot dump flash — recovery requires the
`nrfjprog --recover` (erases UICR) only if the chip allows it, otherwise glitching.

## e-bike relevance

Nordic nRF52 parts appear in BLE displays/remotes (Bosch Smart System remote, some
Bafang displays, ANT+/BLE sensors). Less common in the main drive unit (that's usually
STM32/Infineon/Renesas).

## Related Notes

- [[03-Hardware/JTAG/STM32 SWD Pinout]]
- [[05-Tools/Gadgets/OpenOCD]]

## Tags

#hardware #jtag #nrf52 #nordic #debug #pinout
