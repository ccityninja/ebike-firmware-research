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

- [[Master Playbook]] — **the single entry point**: kill-chain, per-brand unlock tree, dealer-access matrix, $0 toolchain
- [[00-Meta/MOCs/Master Index]] — full navigation map of the vault
- [[02-Analysis/Notes/00-Index]] — side-by-side comparison of every vendor note + cross-cutting findings

## Brand research notes

| Brand | Note | Handshake difficulty | Status | Evidence |
|-------|------|----------------------|--------|----------|
| **Bafang** | [[02-Analysis/Notes/Bafang]] | ★★ plaintext CAN | `reference` | `cited` |
| **Bosch** | [[02-Analysis/Notes/Bosch]] | ★★★★ challenge/response | `reference` | `cited` |
| **Brose** | [[02-Analysis/Notes/Brose]] | ★★★ | `reference` | `cited` |
| **Shimano** | [[02-Analysis/Notes/Shimano]] | ★★★★ BPSK eTube | `complete` | `hypothesis` |
| **Yamaha** | [[02-Analysis/Notes/Yamaha]] | ★★★ solved | `complete` | `cited` |
| **TSDZ2** | [[02-Analysis/Notes/TSDZ2]] | ★ voltage-only | `active-research` | `cited` |
| **Ananda** | [[02-Analysis/Notes/Ananda]] | ★★ | `active-research` | `hypothesis` |
| **KT / Generic** | [[02-Analysis/Notes/KT_Generic]] | ★ voltage-only | `active-research` | `cited` |
| **VOTOL** | [[02-Analysis/Notes/VOTOL]] | ★★ | `active-research` | `cited` |
| **ASI / Accel** | [[02-Analysis/Notes/ASI_Accel]] | ★★ | `active-research` | `cited` |
| **Kelly** | [[02-Analysis/Notes/Kelly]] | ★★ | `active-research` | `cited` |
| **Phaserunner** | [[02-Analysis/Notes/Phaserunner]] | ★★ | `active-research` | `cited` |
| **VESC Based** | [[02-Analysis/Notes/VESC_Based]] | ★ fully open | `active-research` | `cited` |
| **Xiaomi / Ninebot** *(scooters, adjacent domain)* | [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] | ★★★ BLE CFW + TEA/ECDSA signing | `active-research` | `unverified` |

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
