---
tags: [moc, index, navigation]
date_created: "{{date}}"
---

# eBike Firmware Research — Standards & Documentation MOC

Map of content linking protocol standards, battery specs, and community resources.
The vendor-specific protocol details live inside each brand note §3 (Bus protocols);
this MOC centralizes the *shared* standards and the cross-brand playbooks.

## Communication Standards (written)

- [[Standards/CAN 2.0A-B Specification]] — classic CAN framing
- [[Standards/CAN FD Specification]] — Bosch Smart System (64-byte frames)
- [[Standards/ISO 11898]] — CAN physical + data-link
- [[Standards/UDS (ISO 14229)]] — diagnostic + seed/key flashing gate

## Battery / BMS Standards (written)

- [[Standards/BMS Handshake Elimination]] — **master playbook**
- [[Standards/Smart Battery System (SBS)]] — smart battery registers
- [[Standards/SMBus 2.0-3.0]] — transport + PEC-8

## Proprietary / Vendor Protocols (per brand note §3)

| Vendor | Protocol | Where |
|--------|----------|-------|
| Bosch | eBike Bus over CAN (FD) | [[Analysis/Notes/Bosch]] |
| Brose | 250k extended CAN + DBC | [[Analysis/Notes/Brose]] |
| Shimano | E-TUBE (BPSK 1MHz, 2-wire) | [[Analysis/Notes/Shimano]] |
| Yamaha | 3-pin 2400 8E1 | [[Analysis/Notes/Yamaha]] |
| Bafang | UART 0x11/0x16 + CAN 29-bit | [[Analysis/Notes/Bafang]] |
| TSDZ2 | UART 9600 8N1 | [[Analysis/Notes/TSDZ2]] |
| KT | UART 9600 `0x42 0x54 0x51` | [[Analysis/Notes/KT_Generic]] |
| VOTOL | CAN (map unpublished) | [[Analysis/Notes/VOTOL]] |
| ASI | CANopen SDO | [[Analysis/Notes/ASI_Accel]] |
| Kelly | J1939 | [[Analysis/Notes/Kelly]] |
| VESC | CAN 500k open | [[Analysis/Notes/VESC_Based]] |

## Safety / Regulatory (referenced, not yet written as notes)

- EN 15194 (EPAC), ISO 13849 (functional safety), UL 2849, Class 1/2/3

## Community Resources

- [[Community/Community Resources]] — forums, GitHub, researchers (Endless Sphere,
  casainho/TSDZ2, OpenBattery, Grin, STUnlocker, emtb forums)

## Related MOCs

- [[MOCs/Tools Index]]
- [[MOCs/Firmware Analysis]]
- [[MOCs/Hardware]]
- [[MOCs/Patches]]

## Tags

#moc #standards #protocols #vendor-docs #community #ebike-firmware
