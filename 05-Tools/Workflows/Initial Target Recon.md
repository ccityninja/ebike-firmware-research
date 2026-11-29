---
title: "Workflow: Initial Target Recon"
status: draft
tags: [workflow, recon, firmware, extraction, analysis]
target: ""
date_created: "{{date}}"
---

# Workflow: Initial Target Recon

**Target:** {{target}}
**Date:** {{date}}

## Phase 1: Physical Identification

### Visual Inspection Checklist

- [ ] Photograph all sides of drive unit
- [ ] Photograph all connectors (pin count, keying, color)
- [ ] Photograph any labels/stickers (model, serial, FCC ID, date codes)
- [ ] Identify MCU package(s) - mark location on PCB photos
- [ ] Identify debug headers (SWD, JTAG, UART test points)
- [ ] Identify communication bus connectors (CAN, UART, LIN, proprietary)
- [ ] Identify power stage (MOSFETs, gate drivers, current sense)
- [ ] Identify sensor connectors (torque, speed, cadence, temperature)

### Label Information Extraction

| Field | Value |
|-------|-------|
| Model Number | |
| Serial Number | |
| FCC ID | |
| Date Code | |
| Hardware Revision | |
| Firmware Version (if shown) | |
| Regulatory Marks | |

## Phase 2: Connector Pinout Mapping

### Connector Inventory

| Connector | Pin Count | Pitch | Keying | Suspected Function |
|-----------|-----------|-------|--------|-------------------|

### Pinout Discovery Methods

1. **Continuity Testing** - Multimeter to trace to MCU pins
2. **Oscilloscope/Logic Analyzer** - Capture traffic on unknown pins
3. **Service Manual Cross-Reference** - If available
4. **Community Schematics** - Endless Sphere, GitHub, vendor leaks

### Standard Connector Pinouts (Document Findings)

#### Motor Phase / Power
| Pin | Function | Voltage | Notes |
|-----|----------|---------|-------|

#### Battery / BMS
| Pin | Function | Voltage | Notes |
|-----|----------|---------|-------|

#### Display / HMI
| Pin | Function | Voltage | Notes |
|-----|----------|---------|-------|

#### Sensor / Aux
| Pin | Function | Voltage | Notes |
|-----|----------|---------|-------|

#### Debug / Service
| Pin | Function | Voltage | Notes |
|-----|----------|---------|-------|

## Phase 3: MCU Identification

### MCU Part Numbers

| Location | Part Number | Package | Suspected Role |
|----------|-------------|---------|----------------|

### MCU Family Determination

- [ ] STM32 (markings: STM32Fxxx, STM32Gxxx, STM32Hxxx)
- [ ] NXP (markings: S32K, LPC, MIMXRT)
- [ ] Infineon (markings: XMC, TC2xx, TC3xx)
- [ ] Renesas (markings: R7F, RH850)
- [ ] Nordic (markings: nRF52, nRF91)
- [ ] ESP32 (markings: ESP32, ESP32-S3)
- [ ] Other: ___________

### Bootloader / Protection Status

| MCU | Read Protection | Write Protection | Debug Access |
|-----|-----------------|------------------|--------------|

## Phase 4: Communication Bus Enumeration

### Bus Discovery

| Bus | Connector | Pins | Speed | Protocol Guess |
|-----|-----------|------|-------|----------------|

### Initial Traffic Capture

- [ ] CAN bus - SocketCAN + candump
- [ ] UART - Logic analyzer / USB-UART adapter
- [ ] I2C/SMBus - Logic analyzer / Bus Pirate
- [ ] LIN - Logic analyzer
- [ ] Proprietary - Logic analyzer + custom decode

## Phase 5: Firmware Acquisition Strategy

### Extraction Methods (Priority Order)

1. **Official Update** - Download from vendor site / app
2. **Diagnostic Tool** - Extract via service software
3. **SWD/JTAG** - Direct flash read (if unprotected)
4. **UART Bootloader** - ROM bootloader / DFU
5. **Chip-Off** - Physical flash removal (last resort)

### Firmware Source URLs

| Source | URL | Version | Notes |
|--------|-----|---------|-------|

## Phase 6: Documentation & Archival

### File Naming Convention

```
{{vendor}}-{{model}}-{{component}}-{{date}}-{{version}}.{{ext}}
```

Examples:
- `bafang-m620-mainboard-2026-11-28-hwv1.2.jpg`
- `bafang-m620-firmware-2026-11-28-v3.1.4.bin`
- `bafang-m620-can-capture-2026-11-28-500kbps.log`

### Archive Structure

```
01-Firmware/Images/{{vendor}}/{{model}}/
01-Firmware/Extracted/{{vendor}}/{{model}}/
03-Hardware/PCB/{{vendor}}/{{model}}/
03-Hardware/MCU/{{mcu_part}}/
02-Analysis/Notes/{{vendor}}/{{model}}/
```

## Deliverables

- [ ] Complete photo set in `03-Hardware/PCB/{{vendor}}/{{model}}/`
- [ ] Pinout documentation in `03-Hardware/PCB/{{vendor}}/{{model}}/Pinout.md`
- [ ] MCU datasheets in `03-Hardware/Datasheets/`
- [ ] Firmware images in `01-Firmware/Images/{{vendor}}/{{model}}/`
- [ ] Bus captures in `02-Analysis/Notes/{{vendor}}/{{model}}/Bus_Captures/`
- [ ] Master analysis note: `02-Analysis/Notes/{{vendor}}/{{model}}.md` (from template)

## Next Steps

→ [[05-Tools/Workflows/Hardware Teardown]]
→ [[05-Tools/Workflows/Firmware Extraction]]
→ [[05-Tools/Workflows/Static Analysis]]

## Tags

#workflow #recon #initial-assessment #ebike-firmware
