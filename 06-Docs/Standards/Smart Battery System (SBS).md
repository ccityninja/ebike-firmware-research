---
tags: [standard, protocol, smbus, bms, battery]
protocol_name: "Smart Battery System (SBS)"
layer: "application"
date_created: "{{date}}"
---

# Smart Battery System (SBS) / SMBus

**Protocol:** SBS over SMBus (I2C-compatible) | **Layer:** Application
**Standards:** SBS 1.1, SMBus 2.0/3.0 | **Device address:** 0x0B (smart battery)

## Overview

SBS defines how a "smart battery" reports its state (voltage, current, temperature,
SOC, serial, chemistry) to a host (charger / drive unit) over SMBus. Many e-bike BMS
implement SBS *underneath* a proprietary auth layer — the SBS registers are there, but
a vendor challenge gates the actual charge enable.

## Key registers (Smart Battery Data)

| Register (hex) | Field | Format |
|----------------|-------|--------|
| 0x00 | ManufacturerAccess | vendor-specific |
| 0x03 | BatteryMode | flags (charge controller bits) |
| 0x08 | Temperature | 0.1K (Kelvin, offset 2731.5) |
| 0x09 | Voltage | mV |
| 0x0A | Current | mA (signed: + = charging) |
| 0x0D | RelativeStateOfCharge | % |
| 0x0F | RemainingCapacity | mAh |
| 0x14 | BatteryStatus | error/charging/discharging flags |
| 0x16 | CycleCount | count |
| 0x18 | DesignCapacity | mAh |
| 0x1A | DesignVoltage | mV |
| 0x21 | SerialNumber | 2-byte |
| 0x23 | ManufacturerName | string |
| 0x25 | DeviceName | string |

## BatteryStatus (0x14) bits

| Bit | Meaning |
|-----|---------|
| 0x8000 | OVER_CHARGED_ALARM |
| 0x4000 | TERMINATE_CHARGE_ALARM |
| 0x0080 | FULLY_CHARGED |
| 0x0040 | FULLY_DISCHARGED |
| 0x0020 | INITIALIZED |
| 0x0010 | REMAINING_TIME_ALARM |
| 0x0008 | REMAINING_CAPACITY_ALARM |
| 0x0001 | DISCHARGING |
| 0x0002 | (charger bit) |

## Charge-enable gating

The charger reads 0x09 (voltage) + 0x14 (status). It energizes the main rail only when:

- voltage is within expected range, AND
- no alarm bits set, AND
- (on proprietary systems) the vendor auth challenge passes.

**To bypass:** force the status register clean and voltage sane via [[Tools/Scripts/bms-smbus-decoder]]
spoofing, or drive the charge FET directly.

## Related Notes

- [[Standards/SMBus 2.0-3.0]]
- [[Tools/Scripts/bms-smbus-decoder]]
- [[Standards/BMS Handshake Elimination]]
- [[Standards/BMS Handshake Elimination]]

## Tags

#protocol #smbus #bms #battery #standard #ebike-firmware