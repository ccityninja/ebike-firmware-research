---
tags: [moc, index, navigation]
date_created: "{{date}}"
---

# eBike Firmware Research — Tools Index

Map of content linking all tool notes. Each note is a cheatsheet with install,
quick-reference commands, wiring, and worked examples.

## Flashing / Programming

- [[Tools/Gadgets/ST-Link]] — SWD programmer (`st-flash`), RDP notes
- [[Tools/Gadgets/OpenOCD]] — debug + RDP unlock + GDB server
- [[Tools/Scripts/stm32-flasher]] — STM32 ROM UART bootloader (BOOT0)

## Firmware Extraction / Analysis

- [[Tools/Scripts/binwalk-extractor]] — carve embedded files, entropy analysis

## Protocol Analysis

- [[Tools/Scripts/can-sniffer]] — SocketCAN + can-utils (`candump`/`cansend`)
- [[Tools/Scripts/bms-smbus-decoder]] — SBS registers, PEC-8, Arduino spoof sketch
- [[Tools/Scripts/uart-baud-detector]] — identify the baud rate
- [[Tools/Gadgets/logic-analyzer]] — sigrok/PulseView capture + decode
- [[Tools/Gadgets/bus-pirate]] — I2C/SMBus/UART probe
- [[Tools/Gadgets/usb-can-adapter]] — CANable/PCAN hardware

## Not yet written (add as needed, use [[00-Meta/Templates/Tool Cheatsheet|Tool Cheatsheet template]])

- nrf-flasher (`nrfjprog`), esp32-flasher (`esptool`), ch341a programmer
- Ghidra/IDA/radare2 script notes
- J-Link config, OpenOCD configs

## Related MOCs

- [[MOCs/Firmware Analysis]]
- [[MOCs/Hardware]]
- [[MOCs/Patches]]
- [[MOCs/Standards]]

## Tags

#moc #tools-index #ebike-firmware
