---
tags: [moc, index, navigation]
date_created: "2026-11-28"
---

# eBike Firmware Research — Hardware MOC

Map of content linking hardware documentation, MCU pinouts, and debug interfaces.
The per-brand PCB/MCU details live inside each [[00-Meta/Templates/Firmware Analysis|brand note]]
(§5 Hardware, §6 MCU) — this MOC centralizes the *cross-brand* hardware references.

## Debug Interfaces (the reusable, cross-brand pieces)

- [[03-Hardware/JTAG/STM32 SWD Pinout]] — STM32 SWDIO/SWCLK wiring
- [[03-Hardware/JTAG/Nordic nRF52 SWD Pinout]] — nRF52 + APPROTECT
- [[05-Tools/Gadgets/ST-Link]] — the $5 SWD programmer
- [[05-Tools/Gadgets/OpenOCD]] — debug + RDP unlock
- [[05-Tools/Gadgets/bus-pirate]] — I2C/SMBus/UART probe
- [[05-Tools/Gadgets/logic-analyzer]] — sigrok/PulseView capture
- [[05-Tools/Gadgets/usb-can-adapter]] — CANable/PCAN

## MCU Pinouts (written so far)

- [[03-Hardware/MCU/STM32F103xB Pinout]] — the ubiquitous controller MCU

*Pinouts for the other families (STM32F3/F4/G4, NXP S32K, Infineon XMC, Renesas
RH850, ESP32) are not yet written — add them as needed using the
[[00-Meta/Templates/MCU Pinout|MCU Pinout template]].*

## Where the per-brand hardware lives

| Brand | MCU / chipset (from the brand note) |
|-------|--------------------------------------|
| Bafang | STC15W4K56S4 / IAP15W4K61S4 / STC15F2K60S2 (BBS), GD32F303RCT6 (CAN) — [[02-Analysis/Notes/Bafang]] |
| Bosch | not publicly confirmed — [[02-Analysis/Notes/Bosch]] |
| Brose | MC9S12XEQ512 — [[02-Analysis/Notes/Brose]] |
| Shimano | Renesas R2A240 60F020 (BMS) + TI BQ77PL900 (AFE) — [[02-Analysis/Notes/Shimano]] |
| Yamaha | Toshiba TMPM475FYFG — [[02-Analysis/Notes/Yamaha]] |
| TSDZ2 | STM8S105 — [[02-Analysis/Notes/TSDZ2]] |
| KT | STM8 — [[02-Analysis/Notes/KT_Generic]] |
| VESC | STM32F405 — [[02-Analysis/Notes/VESC_Based]] |

## Related MOCs

- [[00-Meta/MOCs/Tools Index]]
- [[00-Meta/Templates/Firmware Analysis]]
- [[00-Meta/MOCs/Patches]]
- [[00-Meta/MOCs/Standards]]

## Tags

#moc #hardware #pcb #mcu #ebike-firmware
