---
tags: [moc, index, navigation]
date_created: "2026-11-28"
---

# eBike Firmware Research — Standards & Documentation MOC

Map of content linking protocol standards, battery specs, and community resources.
The vendor-specific protocol details live inside each brand note §3 (Bus protocols);
this MOC centralizes the *shared* standards and the cross-brand playbooks.

## Attack & Access Playbooks (written)

- [[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — emulate the dealer dongle (Bosch/Brose/Shimano)
- [[06-Docs/Standards/Dealer Access — Free Path]] — **$0 dealer access matrix** (Brose ✅ / Panasonic ✅ / Shimano ⚠ / Bosch ❌)
- [[06-Docs/Standards/Dealer Access — Parameter Surface]] — **what a dealer session can change**: speed/region/wheel ✅, current limits ❌ (firmware)
- [[06-Docs/Standards/Fault Injection & Voltage Glitching]] — drop RDP with a glitch
- [[06-Docs/Standards/Side-Channel Power Analysis]] — recover keys with SPA/DPA
- [[06-Docs/Standards/OTA Updates & Anti-Rollback]] — version gate + downgrade race

## Communication Standards (written)

- [[06-Docs/Standards/CAN 2.0A-B Specification]] — classic CAN framing
- [[06-Docs/Standards/CAN FD Specification]] — Bosch Smart System (64-byte frames)
- [[06-Docs/Standards/ISO 11898]] — CAN physical + data-link
- [[06-Docs/Standards/UDS (ISO 14229)]] — diagnostic + seed/key flashing gate

## Battery / BMS Standards (written)

- [[06-Docs/Standards/BMS Handshake Elimination]] — **master playbook**
- [[06-Docs/Standards/Smart Battery System (SBS)]] — smart battery registers
- [[06-Docs/Standards/SMBus 2.0-3.0]] — transport + PEC-8

## Proprietary / Vendor Protocols (per brand note §3)

| Vendor | Protocol | Where |
|--------|----------|-------|
| Bosch | eBike Bus over CAN (FD) | [[02-Analysis/Notes/Bosch]] |
| Brose | 250k extended CAN + DBC | [[02-Analysis/Notes/Brose]] |
| Shimano | E-TUBE (BPSK 1MHz, 2-wire) | [[02-Analysis/Notes/Shimano]] |
| Yamaha | 3-pin 2400 8E1 | [[02-Analysis/Notes/Yamaha]] |
| Bafang | UART 0x11/0x16 + CAN 29-bit | [[02-Analysis/Notes/Bafang]] |
| TSDZ2 | UART 9600 8N1 | [[02-Analysis/Notes/TSDZ2]] |
| KT | UART 9600 `0x42 0x54 0x51` | [[02-Analysis/Notes/KT_Generic]] |
| VOTOL | CAN (map unpublished) | [[02-Analysis/Notes/VOTOL]] |
| ASI | CANopen SDO | [[02-Analysis/Notes/ASI_Accel]] |
| Kelly | J1939 | [[02-Analysis/Notes/Kelly]] |
| VESC | CAN 500k open | [[02-Analysis/Notes/VESC_Based]] |

## Safety / Regulatory (referenced, not yet written as notes)

- EN 15194 (EPAC), ISO 13849 (functional safety), UL 2849, Class 1/2/3

## Community Resources

- [[06-Docs/Community/Community Resources]] — forums, GitHub, researchers (Endless Sphere,
  casainho/TSDZ2, OpenBattery, Grin, STUnlocker, emtb forums)

## Related MOCs

- [[00-Meta/MOCs/Tools Index]]
- [[00-Meta/Templates/Firmware Analysis]]
- [[00-Meta/MOCs/Hardware]]
- [[00-Meta/MOCs/Patches]]

## Tags

#moc #standards #protocols #vendor-docs #community #ebike-firmware
