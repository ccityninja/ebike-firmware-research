---
title: "Glossary"
status: reference
tags: [glossary, reference, terminology]
date_created: "2026-11-29"
---

# Glossary

Terms used across the vault, grouped by domain. Where a term is brand-specific it
says so; generic protocol names are spelled out once here and used unqualified
elsewhere.

## Drive systems and rider interface

| Term | Meaning |
| --- | --- |
| **BES2 / BES3** | Bosch eBike System 2 (Gen 2–4) and the "smart system" (2022+, Gen 4-Smart/5). BES3 adds BLE/USB surfaces on top of the CAN bus. |
| **Drive unit (DU)** | The motor + controller assembly. "Motor" is used loosely for the same thing. |
| **TCU** | Controller/telemetry unit on the handlebar (Specialized/Brose). Not the motor controller. |
| **Display** | Handlebar unit; on UART platforms (TSDZ2, KT) it is the trust anchor that holds speed/assist policy. |
| **PAS** | Pedal Assist Sensor — cadence (and sometimes torque) input that gates motor assist. |
| **Torque sensor** | Measures rider torque; usually inside the bottom bracket, not the motor. |
| **Throttle** | Direct rider power request, independent of pedalling. |
| **Derestriction** | Removing or raising the speed cut-off. Illegal on public roads in most jurisdictions. |
| **CFW** | Custom firmware (usually the Xiaomi/Ninebot scooter scene). |
| **EUC** | Electric unicycle. |

## Batteries and charging

| Term | Meaning |
| --- | --- |
| **BMS** | Battery Management System — cell monitoring, balancing, protection, and often a handshake with the charger/drive unit. |
| **AFE** | Analog Front End — the chip that measures cell voltages/currents on behalf of the BMS. |
| **SBS** | Smart Battery System — the SMBus-based battery spec (data, status, and optional authentication). |
| **SMBus** | System Management Bus, an I²C derivative with timeouts and a fixed address set. |
| **Handshake** | Challenge/response between battery, charger and drive unit that gates third-party parts. |
| **Sense pin bypass** | Forcing a charger's 5 V presence/sense line so the drive unit believes a genuine charger is attached. |

## Buses and protocols

| Term | Meaning |
| --- | --- |
| **CAN / CAN FD** | Controller Area Network (ISO 11898-1); FD is the flexible-data-rate variant with larger payloads. |
| **ISO-TP** | ISO 15765-2 transport — segments long payloads over CAN. |
| **UDS** | Unified Diagnostic Services (ISO 14229). `0x27` = SecurityAccess (seed/key), `0x34` = RequestDownload. |
| **DTC** | Diagnostic Trouble Code. |
| **J1939 / PGN** | Heavy-vehicle CAN profile; PGN is its Parameter Group Number. |
| **BLE** | Bluetooth Low Energy — the phone-app channel on smart systems and scooters. |

## Silicon and debug

| Term | Meaning |
| --- | --- |
| **MCU** | Microcontroller. Common families here: STM32, GD32, STM8, HCS12/9S12X, TMPM475, M37512, nRF52. |
| **SWD** | Serial Wire Debug — two-wire ARM debug port. |
| **JTAG** | Four/five-wire debug and boundary-scan interface. |
| **BDM** | Background Debug Mode — NXP/HCS12 debug interface (the HCS12 equivalent of SWD). |
| **SWIM** | Single-Wire Interface Module — STM8 debug interface. |
| **RDP** | Readout Protection on STM32; blocks flash reads until erased or glitched. |
| **APPROTECT** | Nordic nRF52 debug lock; can be defeated by erasing (losing the app) or by glitching. |
| **Bootloader** | On-chip code that accepts firmware over UART/USB/CAN before the application runs. |

## Security concepts

| Term | Meaning |
| --- | --- |
| **Challenge/response** | Verifier sends a nonce, device returns a keyed response. Replay fails when the nonce changes. |
| **Seed/key** | UDS SecurityAccess pattern: ECU sends a seed, tester returns the derived key. |
| **Secure boot** | Only signed firmware images are accepted by the boot ROM/bootloader. |
| **ECDSA** | Elliptic Curve Digital Signature Algorithm — used for image signing (e.g. Xiaomi/Ninebot). |
| **TEA** | Tiny Encryption Algorithm — lightweight block cipher seen in scooter firmware/CFW work. |
| **Fault injection / glitching** | Disturbing voltage/clock to make a protection check fail open (e.g. skipping RDP). |
| **SPA / DPA** | Simple / Differential Power Analysis — recovering keys from power traces. |
| **Anti-rollback** | Refusing to flash an older (vulnerable) image version. |

## Tooling

| Term | Meaning |
| --- | --- |
| **OpenOCD** | Open On-Chip Debugger; drives SWD/JTAG adapters and can lift RDP. |
| **Ghidra** | NSA's disassembler/decompiler; the free IDA alternative used here. |
| **binwalk** | Firmware carving/extraction (signatures, entropy). |
| **Keystone / Capstone** | Assembler / disassembler engines used by `patch_binary.py`. |
| **MOC** | Map of Content — an Obsidian index note that links a topic's notes. |
