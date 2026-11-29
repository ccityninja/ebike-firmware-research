---
title: "Community Resources Index"
status: draft
tags: [community, forums, github, resources, reference]
date_created: "2026-11-28"
---

# Community Resources Index

Curated list of the real communities, GitHub repos, and researchers driving e-bike
firmware hacking. These are the primary sources for protocol docs, firmware, and tools.

## Forums

| Forum | URL | Focus |
|-------|-----|-------|
| **Endless Sphere** | https://endless-sphere.com/sphere/ | THE hub — motor/controller/firmware hacking, schematics, protocol RE |
| **Electric Bike Review forum** | https://forums.electricbikereview.com/ | Bosch/Bafang/Shimano tuning discussions |
| **EMTB Forums** | https://www.emtbforums.com/ | Bosch/Brose/Shimano tuning + dongles |
| **Pedelecforum (DE)** | https://www.pedelecforum.de/ | German — Bosch/Brose tuning deep dives |
| **4pda (RU)** | https://4pda.to/ | Russian firmware/modding resources |
| **Reddit r/ebikes** | https://reddit.com/r/ebikes | general |
| **Reddit r/ebikehacks** | https://reddit.com/r/ebikehacks | hacks/mods |
| **Reddit r/bafang** | https://reddit.com/r/bafang | Bafang-specific |

## Key GitHub repos

| Repo | URL | What |
|------|-----|------|
| **TSDZ2-Smart-EBike** (casainho) | https://github.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike | Full TSDZ2 firmware RE + OSF |
| **TSDZ2_wiki** | https://github.com/OpenSource-EBike-firmware/TSDZ2_wiki | Protocol docs, flashing, UART comms |
| **Bafang_M500_M600** (OpenSourceEBike) | https://github.com/OpenSourceEBike/Bafang_M500_M600 | Bafang M500/M600 controller RE |
| **OSF-Bafang / BafangTool** | https://github.com/ | Bafang firmware tools |
| **VESC Project** (vedderb) | https://github.com/vedderb/bldc | Open-source FOC controller firmware |
| **VESC Tool** | https://github.com/vedderb/vesc_tool | VESC config GUI |
| **Shimano-E-Tube** (Chrismettal) | https://github.com/Chrismettal/Shimano-E-Tube | Shimano eTube protocol RE |
| **STUnlocker** | https://www.stunlocker.com/ | Shimano E8000/EP8 unlock |
| **OpenBattery** | https://open-battery.org/ | Battery/BMS reverse engineering docs (Bosch, Bafang, etc.) |
| **Bafang Config Tool (OpenSourceEBike)** | https://github.com/OpenSourceEBike/Bafang_Configuration_Tool | Bafang config via UART |

## Researchers / projects

| Name | Focus |
|------|-------|
| **casainho** | TSDZ2 OSF, motor controller RE — the gold standard |
| **Chrismettal** | Shimano eTube, Bosch protocols |
| **OpenBattery project** | Battery BMS + handshake RE (Bosch/Bafang/Specialized) |
| **Apollo Lab** | Bosch battery communication analysis |
| **Grin Technologies (ebikes.ca)** | Cycle Satiator (universal charger), CA3, Phaserunner |

## Universal charger / battery resources

| Resource | URL | Notes |
|----------|-----|-------|
| **Grin Cycle Satiator** | https://ebikes.ca/product-info/cycle-satiator.html | Programmable universal charger — bypasses vendor handshakes |
| **Grin LiGo / Battery** | https://ebikes.ca/ | aftermarket batteries |
| **Daly BMS** | https://www.dalybms.com/ | generic no-handshake BMS |
| **JBD / Overkill Solar BMS** | https://overkillsolar.com/ | open-config BMS |

## Toolchains (per target)

| Target | Compiler | IDE | Debug |
|--------|----------|-----|-------|
| STM32 (Cortex-M) | arm-none-eabi-gcc | VS Code + Cortex-Debug / STM32CubeIDE | ST-Link, J-Link, Black Magic Probe |
| Infineon XMC | arm-none-eabi-gcc / DAVE | DAVE IDE / VS Code | J-Link, BMP |
| ESP32 (segMod MITM) | xtensa-esp32-elf-gcc | ESP-IDF / VS Code | ESP-Prog, JTAG |
| TriCore (Bosch Gen4) | HighTec / TASKING | Aurora / VS Code | Lauterbach, iSYSTEM |

## Legal notes (context only — this vault is research)

- **EU:** 25 km/h pedelec limit (EN 15194); modifying may reclassify as moped (insurance/license/helmet).
- **US:** Class 1/2/3 definitions vary by state; 32 km/h (20 mph) typical.
- **Warranty:** firmware modification voids it.
- **Liability:** you own the risk — test safely, wear a helmet.

## Related Notes

- [[00-Meta/MOCs/Standards]]
- [[02-Analysis/Notes/Bafang]]
- [[02-Analysis/Notes/Bosch]]
- [[02-Analysis/Notes/TSDZ2]]

## Tags

#community #forums #github #resources #ebike-firmware
