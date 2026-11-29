---
tags: [moc, index, navigation]
date_created: "2026-11-28"
---

# eBike Firmware Research — Patches MOC

Map of content linking binary patches, modifications, and custom firmware.
Every brand note carries its own §8 (speed derestriction), §9 (throttle/power),
§10 (BMS handshake) and §13 (install manual) — this MOC indexes those sections
plus the cross-brand shared patches.

## Speed Limiter / Derestriction (per brand note §8)

- [[02-Analysis/Notes/Bafang]] — CAN `0x05103203` speed byte, wheel-circumf spoof, password 1919
- [[02-Analysis/Notes/Bosch]] — tuning dongles (BadassBox/Volspeed/SpeedBox), rim-magnet trick
- [[02-Analysis/Notes/Brose]] — 45 km/h C97292 image, WinOLS map edit
- [[02-Analysis/Notes/Shimano]] — region spoof, STUnlocker, E-TUBE
- [[02-Analysis/Notes/Yamaha]] — emulator dongle, motor validates battery
- [[02-Analysis/Notes/TSDZ2]] — OSF unlimited, VLCD config
- [[02-Analysis/Notes/KT_Generic]] — P1–P5 display params
- [[02-Analysis/Notes/VOTOL]] — PC software, flux weakening
- [[02-Analysis/Notes/ASI_Accel]] — BACDoor config
- [[02-Analysis/Notes/Kelly]] — KDS param table
- [[02-Analysis/Notes/Phaserunner]] — two-layer limit (CA3 + controller)
- [[02-Analysis/Notes/VESC_Based]] — config field, unsigned, 9 profiles

## BMS / Charger Handshake Elimination (per brand note §10)

- [[02-Analysis/Notes/Bafang]] — GATE 1 (discharge liveness) / GATE 2 (charge data pin)
- [[02-Analysis/Notes/Bosch]] — challenge 0x72/0x73, 5V charge-port sense-pin bypass
- [[02-Analysis/Notes/Brose]] — charge-port 5V bypass (Grin Satiator adapter)
- [[02-Analysis/Notes/Shimano]] — 0x30 challenge, replay accepted, one-way
- [[02-Analysis/Notes/Yamaha]] — **solved** — MCU emulator
- [[02-Analysis/Notes/TSDZ2]] — voltage-only, no handshake
- [[06-Docs/Standards/BMS Handshake Elimination]] — **master playbook** (spoof / bypass / replace)

## Third-Party Battery / Charger (per brand note §11–12)

- [[02-Analysis/Notes/Bafang]] · [[02-Analysis/Notes/Bosch]] · [[02-Analysis/Notes/Brose]]
- [[02-Analysis/Notes/Shimano]] · [[02-Analysis/Notes/Yamaha]] · [[02-Analysis/Notes/TSDZ2]]
- [[02-Analysis/Notes/KT_Generic]] · [[02-Analysis/Notes/VOTOL]] · [[02-Analysis/Notes/ASI_Accel]]
- [[02-Analysis/Notes/Kelly]] · [[02-Analysis/Notes/Phaserunner]] · [[02-Analysis/Notes/VESC_Based]]

## Custom Firmware Builds

- [[02-Analysis/Notes/TSDZ2]] — casainho OSF (open-source, full build/flash)
- [[02-Analysis/Notes/VESC_Based]] — VESC project (open FOC firmware)
- [[02-Analysis/Notes/Bafang]] — OSF-Bafang / K1 Flash

## Installation Guides (per brand note §13)

Every brand note has a full step-by-step install manual. The shared tooling:

- [[05-Tools/Gadgets/ST-Link]] — SWD flash
- [[05-Tools/Scripts/stm32-flasher]] — UART bootloader
- [[05-Tools/Gadgets/OpenOCD]] — debug + RDP unlock
- [[05-Tools/Scripts/can-sniffer]] — CAN flash/config

## Related MOCs

- [[00-Meta/MOCs/Tools Index]]
- [[00-Meta/Templates/Firmware Analysis]]
- [[00-Meta/MOCs/Hardware]]
- [[00-Meta/MOCs/Standards]]

## Tags

#moc #patches #speed-unlock #bms #custom-firmware #ebike-firmware
