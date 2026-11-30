---
title: eBike Firmware Research
tags: [index, moc, home]
---

# eBike Firmware & Hardware Hacking Research

Authorized security research into e-bike motor firmware, controller hardware, and
battery/charger protocols — derestriction, third-party battery & charger support,
BMS handshake elimination, and full install/flash guides across 14 vendor ecosystems
(13 e-bike drive systems plus Xiaomi/Ninebot consumer scooters).

> **Scope:** authorized penetration testing & embedded systems research. Every claim
> is cited to a real source; unproven byte offsets are explicitly flagged as
> hypotheses with a measurement procedure, never presented as fact.

## Start here

- [[Plain English Guide]] — **new to all this?** Start here — plain answers, no jargon
- [[Glossary]] — every scary word explained in one line
- [[Master Playbook]] — **the single entry point**: kill-chain, per-brand unlock tree, dealer-access matrix, $0 toolchain
- [[Flashable Firmware Index]] — **what firmware we can actually flash today** (downloads + methods)
- [[Limits — What You Can and Can't Do]] — **per-brand can/can't matrix** (the honest reality)
- [[First Flashing Session — TSDZ2]] — **hands-on**: your first firmware flash, step-by-step
- [[Ways to Talk to Your Bike]] — **comms decision guide**: CAN / UART / SMBus / BLE / SWD, and how to spot which one
- [[CAN Bus Hands-On Guide]] — **hands-on CAN**: sniff, decode, query (UDS), inject — step-by-step
- [[Hacks & Mods — Plain-Language Walkthroughs]] — **the actual hacks**: speed unlocks, BMS/charger bypass, other mods — per brand, in plain words
- [[00-Meta/MOCs/Master Index]] — full navigation map of the vault
- [[02-Analysis/Notes/00-Index]] — side-by-side comparison of every vendor note + cross-cutting findings

## Brand research notes

| Brand | Note | Handshake difficulty |
|-------|------|----------------------|
| **Bafang** | [[02-Analysis/Notes/Bafang]] | ★★ plaintext CAN |
| **Bosch** | [[02-Analysis/Notes/Bosch]] | ★★★★ challenge/response |
| **Brose** | [[02-Analysis/Notes/Brose]] | ★★★ |
| **Shimano** | [[02-Analysis/Notes/Shimano]] | ★★★★ BPSK eTube |
| **Yamaha** | [[02-Analysis/Notes/Yamaha]] | ★★★ solved |
| **TSDZ2** | [[02-Analysis/Notes/TSDZ2]] | ★ voltage-only |
| **Ananda** | [[02-Analysis/Notes/Ananda]] | ★★ |
| **KT / Generic** | [[02-Analysis/Notes/KT_Generic]] | ★ voltage-only |
| **VOTOL** | [[02-Analysis/Notes/VOTOL]] | ★★ |
| **ASI / Accel** | [[02-Analysis/Notes/ASI_Accel]] | ★★ |
| **Kelly** | [[02-Analysis/Notes/Kelly]] | ★★ |
| **Phaserunner** | [[02-Analysis/Notes/Phaserunner]] | ★★ |
| **VESC Based** | [[02-Analysis/Notes/VESC_Based]] | ★ fully open |
| **Xiaomi / Ninebot** *(scooters, adjacent domain)* | [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] | ★★★ BLE CFW + TEA/ECDSA signing |

## Key cross-cutting playbooks

- [[06-Docs/Standards/BMS Handshake Elimination]] — **master playbook** (spoof / bypass / replace-BMS)
- [[06-Docs/Standards/CAN 2.0A-B Specification]] · [[06-Docs/Standards/CAN FD Specification]] · [[06-Docs/Standards/UDS (ISO 14229)]]
- [[06-Docs/Standards/Smart Battery System (SBS)]] · [[06-Docs/Standards/SMBus 2.0-3.0]]

## Tooling

- [[00-Meta/MOCs/Tools Index]] — every tool cheatsheet
- [[00-Meta/Templates/Firmware Analysis]] — brand-by-brand MCU map
- [[00-Meta/MOCs/Hardware]] — JTAG/SWD pinouts + debug interfaces
- [[00-Meta/MOCs/Patches]] — speed unlocks + BMS mods index

## Workflows

- [[05-Tools/Workflows/Hardware Teardown]] → [[05-Tools/Workflows/Firmware Extraction]] → [[05-Tools/Workflows/Static Analysis]] → [[05-Tools/Workflows/Dynamic Analysis]]
- [[05-Tools/Workflows/BMS Protocol Reverse Engineering]]
- [[05-Tools/Workflows/TSDZ2 Firmware Flash via STLINK]]

## Community

- [[06-Docs/Community/Community Resources]] — forums, GitHub, researchers
