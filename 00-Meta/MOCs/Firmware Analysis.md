---
tags: [moc, index, navigation]
date_created: "{{date}}"
---

# eBike Firmware Research — Firmware Analysis MOC

Map of content linking all firmware analysis notes. The consolidated brand notes
in `Analysis/Notes/` are the primary deliverables — each covers every model in that
vendor's ecosystem under one roof.

## Consolidated Brand Notes

- [[Analysis/Notes/Bafang]] — M400/M500/M600/M620, G310/G510, displays, UART+CAN split
- [[Analysis/Notes/Bosch]] — Gen2/3/4 + Smart System, KIOX/Intuvia/Nyon/Purion
- [[Analysis/Notes/Brose]] — Drive S/T/C (Specialized Levo/Kenevo/Tero)
- [[Analysis/Notes/Shimano]] — STEPS E5000–E8000, EP8/EP600/EP801, Di2
- [[Analysis/Notes/Yamaha]] — PWseries/PW-X/PW-ST/PW-CE
- [[Analysis/Notes/TSDZ2]] — Tongsheng OSF + stock
- [[Analysis/Notes/Ananda]] — M100/M125/M129, CAN ID map
- [[Analysis/Notes/KT_Generic]] — KT/Kunteng S06S, STM8, 9600 UART
- [[Analysis/Notes/VOTOL]] — EM-50/EM-100/EM-150
- [[Analysis/Notes/ASI_Accel]] — BAC family, CANopen
- [[Analysis/Notes/Kelly]] — KLS families, J1939
- [[Analysis/Notes/Phaserunner]] — Grin/ASI lineage
- [[Analysis/Notes/VESC_Based]] — open FOC, STM32F405

## Comparison

- [[Analysis/Notes/00-Index]] — side-by-side comparison + cross-cutting findings

## Not yet researched

- Panasonic (GX Ultimate / GX Power Plus)
- Darfon / BionX
- Xiaomi / Ninebot (scooter side)

## By MCU Family (cross-reference)

The MCU in each brand's drive unit — see the individual brand note for the confirmed
part number and extraction path:

| MCU | Found in |
|-----|----------|
| STM32F103 / GD32F303 | Bafang CAN, VESC (F405), VOTOL, TCU (Brose) |
| STM8S105 | TSDZ2, KT |
| MC9S12XEQ512 (Freescale) | Brose drive unit |
| Toshiba TMPM475FYFG | Yamaha |
| Renesas R2A240 / RX | Shimano BMS / drive unit (inference) |
| STC15W4K / IAP15W | Bafang BBS controllers |

## Related MOCs

- [[MOCs/Tools Index]]
- [[MOCs/Hardware]]
- [[MOCs/Patches]]
- [[MOCs/Standards]]

## Tags

#moc #firmware-analysis #ebike-firmware
