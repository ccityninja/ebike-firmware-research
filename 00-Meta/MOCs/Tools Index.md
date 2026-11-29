---
tags: [moc, index, navigation]
date_created: "2026-11-28"
---

# eBike Firmware Research — Tools Index

Map of content linking all tool notes. Each note is a cheatsheet with install,
quick-reference commands, wiring, and worked examples.

## Flashing / Programming

- [[05-Tools/Gadgets/ST-Link]] — SWD programmer (`st-flash`), RDP notes
- [[05-Tools/Gadgets/OpenOCD]] — debug + RDP unlock + GDB server
- [[05-Tools/Scripts/stm32-flasher]] — STM32 ROM UART bootloader (BOOT0)

## Firmware Extraction / Analysis

- [[05-Tools/Scripts/binwalk-extractor]] — carve embedded files, entropy analysis

## Protocol Analysis

- [[05-Tools/Scripts/can-sniffer]] — SocketCAN + can-utils (`candump`/`cansend`)
- [[05-Tools/Scripts/bms-smbus-decoder]] — SBS registers, PEC-8, Arduino spoof sketch
- [[05-Tools/Scripts/uart-baud-detector]] — identify the baud rate
- [[05-Tools/Gadgets/logic-analyzer]] — sigrok/PulseView capture + decode
- [[05-Tools/Gadgets/bus-pirate]] — I2C/SMBus/UART probe
- [[05-Tools/Gadgets/usb-can-adapter]] — CANable/PCAN hardware

## Not yet written (add as needed, use [[00-Meta/Templates/Tool Cheatsheet|Tool Cheatsheet template]])

- nrf-flasher (`nrfjprog`), esp32-flasher (`esptool`), ch341a programmer
- Ghidra/IDA/radare2 script notes
- J-Link config, OpenOCD configs

## Related MOCs

- [[00-Meta/Templates/Firmware Analysis]]
- [[00-Meta/MOCs/Hardware]]
- [[00-Meta/MOCs/Patches]]
- [[00-Meta/MOCs/Standards]]

## Tags

#moc #tools-index #ebike-firmware
