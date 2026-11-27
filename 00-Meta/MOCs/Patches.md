---
tags: [moc, index, navigation]
date_created: "{{date}}"
---

# eBike Firmware Research — Patches MOC

Map of content linking binary patches, modifications, and custom firmware.
Every brand note carries its own §8 (speed derestriction), §9 (throttle/power),
§10 (BMS handshake) and §13 (install manual) — this MOC indexes those sections
plus the cross-brand shared patches.

## Speed Limiter / Derestriction (per brand note §8)

- [[Analysis/Notes/Bafang]] — CAN `0x05103203` speed byte, wheel-circumf spoof, password 1919
- [[Analysis/Notes/Bosch]] — tuning dongles (BadassBox/Volspeed/SpeedBox), rim-magnet trick
- [[Analysis/Notes/Brose]] — 45 km/h C97292 image, WinOLS map edit
- [[Analysis/Notes/Shimano]] — region spoof, STUnlocker, E-TUBE
- [[Analysis/Notes/Yamaha]] — emulator dongle, motor validates battery
- [[Analysis/Notes/TSDZ2]] — OSF unlimited, VLCD config
- [[Analysis/Notes/KT_Generic]] — P1–P5 display params
- [[Analysis/Notes/VOTOL]] — PC software, flux weakening
- [[Analysis/Notes/ASI_Accel]] — BACDoor config
- [[Analysis/Notes/Kelly]] — KDS param table
- [[Analysis/Notes/Phaserunner]] — two-layer limit (CA3 + controller)
- [[Analysis/Notes/VESC_Based]] — config field, unsigned, 9 profiles

## BMS / Charger Handshake Elimination (per brand note §10)

- [[Analysis/Notes/Bafang]] — GATE 1 (discharge liveness) / GATE 2 (charge data pin)
- [[Analysis/Notes/Bosch]] — challenge 0x72/0x73, 5V charge-port sense-pin bypass
- [[Analysis/Notes/Brose]] — charge-port 5V bypass (Grin Satiator adapter)
- [[Analysis/Notes/Shimano]] — 0x30 challenge, replay accepted, one-way
- [[Analysis/Notes/Yamaha]] — **solved** — MCU emulator
- [[Analysis/Notes/TSDZ2]] — voltage-only, no handshake
- [[Standards/BMS Handshake Elimination]] — **master playbook** (spoof / bypass / replace)

## Third-Party Battery / Charger (per brand note §11–12)

- [[Analysis/Notes/Bafang]] · [[Analysis/Notes/Bosch]] · [[Analysis/Notes/Brose]]
- [[Analysis/Notes/Shimano]] · [[Analysis/Notes/Yamaha]] · [[Analysis/Notes/TSDZ2]]
- [[Analysis/Notes/KT_Generic]] · [[Analysis/Notes/VOTOL]] · [[Analysis/Notes/ASI_Accel]]
- [[Analysis/Notes/Kelly]] · [[Analysis/Notes/Phaserunner]] · [[Analysis/Notes/VESC_Based]]

## Custom Firmware Builds

- [[Analysis/Notes/TSDZ2]] — casainho OSF (open-source, full build/flash)
- [[Analysis/Notes/VESC_Based]] — VESC project (open FOC firmware)
- [[Analysis/Notes/Bafang]] — OSF-Bafang / K1 Flash

## Installation Guides (per brand note §13)

Every brand note has a full step-by-step install manual. The shared tooling:

- [[Tools/Gadgets/ST-Link]] — SWD flash
- [[Tools/Scripts/stm32-flasher]] — UART bootloader
- [[Tools/Gadgets/OpenOCD]] — debug + RDP unlock
- [[Tools/Scripts/can-sniffer]] — CAN flash/config

## Related MOCs

- [[MOCs/Tools Index]]
- [[MOCs/Firmware Analysis]]
- [[MOCs/Hardware]]
- [[MOCs/Standards]]

## Tags

#moc #patches #speed-unlock #bms #custom-firmware #ebike-firmware
