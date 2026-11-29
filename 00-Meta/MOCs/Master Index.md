---
tags: [moc, index, navigation]
date_created: "2026-11-28"
---

# eBike Firmware Research — Master Index

Top-level navigation for the entire eBike firmware research vault.

## Quick Start

- [[Master Playbook]] — **read this first**: kill-chain + per-brand unlock + dealer access + $0 tools
- [[00-Meta/MOCs/Tools Index]] — all tools with cheatsheets
- [[00-Meta/Templates/Firmware Analysis]] — per-brand analysis notes
- [[00-Meta/MOCs/Hardware]] — PCB, MCU pinouts, datasheets, JTAG
- [[00-Meta/MOCs/Patches]] — speed unlocks, BMS mods, custom firmware
- [[00-Meta/MOCs/Standards]] — protocols, vendor docs, community resources
- [[00-Meta/MOCs/Firmware Analysis]] — per-brand firmware analysis workflow

## Reference and process

- [[06-Docs/Glossary]] — terminology used across the vault
- [[02-Analysis/Evidence Matrix]] — what each note's claims rest on
- [[06-Docs/Firmware Manifest]] — image hashes behind the offsets
- [[CONTRIBUTING]] — evidence levels, schema, review rules
- [[CHANGELOG]] — what changed, per release

## Brand Notes (the consolidated research deliverable)

Every brand note has the same 16-section structure: overview, comms topology,
bus protocols, firmware, hardware, MCU, debug/extraction, speed derestriction,
throttle/power tuning, **BMS/charger handshake elimination**, third-party
battery + charger support, install manual, tools, diagrams, references.

| Brand | Note | Handshake difficulty |
|-------|------|----------------------|
| **Bafang** | [[02-Analysis/Notes/Bafang]] | ★★ (plaintext CAN, no crypto) |
| **Bosch** | [[02-Analysis/Notes/Bosch]] | ★★★★ (challenge 0x72/0x73) |
| **Brose** | [[02-Analysis/Notes/Brose]] | ★★★ (MC9S12XEQ512 unlocked) |
| **Shimano** | [[02-Analysis/Notes/Shimano]] | ★★★★ (BPSK eTube, BMS validates motor) |
| **Yamaha** | [[02-Analysis/Notes/Yamaha]] | ★★★ (solved — emulator works) |
| **TSDZ2** | [[02-Analysis/Notes/TSDZ2]] | ★ (voltage-only) |
| **Ananda** | [[02-Analysis/Notes/Ananda]] | ★★ (no OSS firmware path) |
| **KT / Generic** | [[02-Analysis/Notes/KT_Generic]] | ★ (voltage-only) |
| **VOTOL** | [[02-Analysis/Notes/VOTOL]] | ★★ (optional CAN BMS) |
| **ASI / Accel** | [[02-Analysis/Notes/ASI_Accel]] | ★★ (optional CANopen BMS) |
| **Kelly** | [[02-Analysis/Notes/Kelly]] | ★★ (J1939) |
| **Phaserunner** | [[02-Analysis/Notes/Phaserunner]] | ★★ (two-layer limit) |
| **VESC Based** | [[02-Analysis/Notes/VESC_Based]] | ★ (fully open) |
| **Panasonic** | *(not yet researched — see [[00-Meta/Templates/Firmware Analysis]])* | — |

See the side-by-side comparison in [[02-Analysis/Notes/00-Index]].

## Workflow Entry Points

- [[05-Tools/Workflows/Initial Target Recon]] — physical identification first
- [[05-Tools/Workflows/Hardware Teardown]] — open the unit safely
- [[05-Tools/Workflows/Firmware Extraction]] — dump firmware
- [[05-Tools/Workflows/Static Analysis]] — Ghidra/IDA
- [[05-Tools/Workflows/Dynamic Analysis]] — GDB/OpenOCD

## The BMS / Charger Handshake (cross-cutting)

- [[06-Docs/Standards/BMS Handshake Elimination]] — **master playbook** (spoof / bypass / replace-BMS)
- [[06-Docs/Standards/Smart Battery System (SBS)]] — smart battery registers
- [[06-Docs/Standards/SMBus 2.0-3.0]] — transport + PEC-8
- [[05-Tools/Scripts/bms-smbus-decoder]] — sniff + spoof with Arduino/STM32

## Protocol Standards

- [[06-Docs/Standards/CAN 2.0A-B Specification]]
- [[06-Docs/Standards/CAN FD Specification]] (Bosch Smart System)
- [[06-Docs/Standards/ISO 11898]]
- [[06-Docs/Standards/UDS (ISO 14229)]] (seed/key flashing gate)

## Tool Cheatsheets

- [[05-Tools/Gadgets/ST-Link]] — SWD flashing
- [[05-Tools/Gadgets/OpenOCD]] — debug + RDP unlock
- [[05-Tools/Scripts/stm32-flasher]] — UART ROM bootloader
- [[05-Tools/Scripts/binwalk-extractor]] — firmware extraction
- [[05-Tools/Scripts/can-sniffer]] — SocketCAN + can-utils
- [[05-Tools/Scripts/uart-baud-detector]] — find the baud rate
- [[05-Tools/Gadgets/logic-analyzer]] — sigrok/PulseView
- [[05-Tools/Gadgets/bus-pirate]] — I2C/SMBus/UART
- [[05-Tools/Gadgets/usb-can-adapter]] — CANable/PCAN

## Community Resources

- [[06-Docs/Community/Community Resources]] — forums, GitHub repos, researchers

## Tags

#moc #master-index #ebike-firmware #navigation
