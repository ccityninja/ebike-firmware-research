---
title: "STM32F103xB Pinout (Medium-density)"
status: draft
tags: [hardware, mcu, stm32, pinout, datasheet]
mcu_part: "STM32F103xB (Medium-density)"
package: "LQFP48/64/100"
date_created: "2026-11-28"
---

# STM32F103xB Pinout (Medium-density)

**Part:** STM32F103C8T6 / F103RBT6 / F103VBT6 (the "Blue Pill" MCU, ubiquitous in
cheap controllers)
**Package:** LQFP48/64/100 | **Core:** Cortex-M3 @ 72MHz | **Flash:** 64–128KB | **RAM:** 20KB

## Key pins (LQFP48)

| Pin | Name | Function | e-bike use |
|-----|------|----------|------------|
| 34 | PA13 | SWDIO | debug |
| 37 | PA14 | SWCLK | debug |
| 44 | BOOT0 | boot mode select | UART/DFU bootloader |
| 12/13 | PA2/PA3 | USART2 TX/RX | display UART (often) |
| 42/43 | PA9/PA10 | USART1 TX/RX | programming UART |
| 21/22 | PB10/PB11 | I2C2 / USART3 | BMS SMBus |
| 45/46 | PB8/PB9 | CAN1 RX/TX (remap) | CAN bus |
| 8/9 | PC13/PC14 | OSC32 | RTC crystal |

## Boot modes (BOOT0/BOOT1)

| BOOT0 | BOOT1 | Boot from |
|-------|-------|-----------|
| 0 | X | Main flash (normal) |
| 1 | 0 | System (ROM) bootloader — UART/USB DFU |
| 1 | 1 | SRAM |

> **DFU entry:** hold BOOT0 high + reset → system bootloader on USART1 (PA9/PA10) or USB.
> This is the fallback flashing path when SWD is disabled.

## e-bike relevance

The STM32F103 (or the pin-compatible STM8S in older KT/TSDZ2) is the workhorse MCU of
cheap Bafang BBSxx, KT, and generic controllers. Full datasheet + reference manual are
the primary source for pin mapping during PCB RE.

## Datasheets

- [STM32F103xB datasheet (ST)](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf)
- [RM0008 Reference Manual](https://www.st.com/resource/en/reference_manual/rm0008-stm32f101xx-stm32f102xx-stm32f103xx-stm32f105xx-and-stm32f107xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)

## Related Notes

- [[03-Hardware/JTAG/STM32 SWD Pinout]]
- [[05-Tools/Gadgets/ST-Link]]

## Tags

#mcu #stm32 #pinout #hardware #datasheet
