---
tags: [moc, index, navigation]
date_created: "{{date}}"
---

# eBike Firmware Research — Master Index

Top-level navigation for the entire eBike firmware research vault.

## Quick Start

- [[00-Meta/MOCs/Tools Index]] — all tools with cheatsheets
- [[00-Meta/MOCs/Firmware Analysis]] — per-brand analysis notes
- [[00-Meta/MOCs/Hardware]] — PCB, MCU pinouts, datasheets, JTAG
- [[00-Meta/MOCs/Patches]] — speed unlocks, BMS mods, custom firmware
- [[00-Meta/MOCs/Standards]] — protocols, vendor docs, community resources

## Brand Notes (the consolidated research deliverable)

Every brand note has the same 16-section structure: overview, comms topology,
bus protocols, firmware, hardware, MCU, debug/extraction, speed derestriction,
throttle/power tuning, **BMS/charger handshake elimination**, third-party
battery + charger support, install manual, tools, diagrams, references.

| Brand | Note | Handshake difficulty |
|-------|------|----------------------|
| **Bafang** | [[Analysis/Notes/Bafang]] | ★★ (plaintext CAN, no crypto) |
| **Bosch** | [[Analysis/Notes/Bosch]] | ★★★★ (challenge 0x72/0x73) |
| **Brose** | [[Analysis/Notes/Brose]] | ★★★ (MC9S12XEQ512 unlocked) |
| **Shimano** | [[Analysis/Notes/Shimano]] | ★★★★ (BPSK eTube, BMS validates motor) |
| **Yamaha** | [[Analysis/Notes/Yamaha]] | ★★★ (solved — emulator works) |
| **TSDZ2** | [[Analysis/Notes/TSDZ2]] | ★ (voltage-only) |
| **Ananda** | [[Analysis/Notes/Ananda]] | ★★ (no OSS firmware path) |
| **KT / Generic** | [[Analysis/Notes/KT_Generic]] | ★ (voltage-only) |
| **VOTOL** | [[Analysis/Notes/VOTOL]] | ★★ (optional CAN BMS) |
| **ASI / Accel** | [[Analysis/Notes/ASI_Accel]] | ★★ (optional CANopen BMS) |
| **Kelly** | [[Analysis/Notes/Kelly]] | ★★ (J1939) |
| **Phaserunner** | [[Analysis/Notes/Phaserunner]] | ★★ (two-layer limit) |
| **VESC Based** | [[Analysis/Notes/VESC_Based]] | ★ (fully open) |
| **Panasonic** | *(not yet researched — see [[MOCs/Firmware Analysis]])* | — |

See the side-by-side comparison in [[Analysis/Notes/00-Index]].

## Workflow Entry Points

- [[Workflows/Initial Target Recon]] — physical identification first
- [[Workflows/Hardware Teardown]] — open the unit safely
- [[Workflows/Firmware Extraction]] — dump firmware
- [[Workflows/Static Analysis]] — Ghidra/IDA
- [[Workflows/Dynamic Analysis]] — GDB/OpenOCD

## The BMS / Charger Handshake (cross-cutting)

- [[Standards/BMS Handshake Elimination]] — **master playbook** (spoof / bypass / replace-BMS)
- [[Standards/Smart Battery System (SBS)]] — smart battery registers
- [[Standards/SMBus 2.0-3.0]] — transport + PEC-8
- [[Tools/Scripts/bms-smbus-decoder]] — sniff + spoof with Arduino/STM32

## Protocol Standards

- [[Standards/CAN 2.0A-B Specification]]
- [[Standards/CAN FD Specification]] (Bosch Smart System)
- [[Standards/ISO 11898]]
- [[Standards/UDS (ISO 14229)]] (seed/key flashing gate)

## Tool Cheatsheets

- [[Tools/Gadgets/ST-Link]] — SWD flashing
- [[Tools/Gadgets/OpenOCD]] — debug + RDP unlock
- [[Tools/Scripts/stm32-flasher]] — UART ROM bootloader
- [[Tools/Scripts/binwalk-extractor]] — firmware extraction
- [[Tools/Scripts/can-sniffer]] — SocketCAN + can-utils
- [[Tools/Scripts/uart-baud-detector]] — find the baud rate
- [[Tools/Gadgets/logic-analyzer]] — sigrok/PulseView
- [[Tools/Gadgets/bus-pirate]] — I2C/SMBus/UART
- [[Tools/Gadgets/usb-can-adapter]] — CANable/PCAN

## Community Resources

- [[Community/Community Resources]] — forums, GitHub repos, researchers

## Tags

#moc #master-index #ebike-firmware #navigation
