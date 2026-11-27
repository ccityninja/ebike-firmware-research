---
tags: [standard, protocol, smbus, i2c, bms]
protocol_name: "SMBus 2.0/3.0"
layer: "data-link + application"
date_created: "{{date}}"
---

# SMBus 2.0 / 3.0

**Protocol:** System Management Bus | **Layer:** Data-Link + Application
**Standards:** SMBus 2.0 (2000), SMBus 3.0 (2014)

## Overview

SMBus is a derivative of I²C with stricter electrical/timing specs, defined timeouts,
and packet error checking (PEC). It's the transport the Smart Battery System (SBS) uses,
and thus the transport most e-bike BMS ↔ charger handshakes run on.

## vs I²C

| Feature | I²C | SMBus |
|---------|-----|-------|
| Voltage | 3.3/5V | 3.3V (low-power) |
| Speed | up to 3.4 Mbit/s | 10k–100k (1M in 3.0) |
| Timeouts | none | 25–35 ms defined |
| PEC | optional | defined (CRC-8) |
| Bus reset | none | defined via timeout |

## Device addressing

| Address | Device |
|---------|--------|
| 0x0B | Smart Battery (SBS) |
| 0x09 | Smart Battery Charger (optional) |
| 0x12 | Smart Battery Selector |
| 0x08 | Host |

## PEC (CRC-8)

SMBus appends a CRC-8 (poly 0x07, init 0x00) over address+command+data. Some BMS
implementations *require* correct PEC — a spoof that omits PEC fails. Compute it:

```python
def pec8(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc
```

## e-bike relevance

- Battery BMS (Bosch/Shimano/Brose/Bafang) expose SMBus with a proprietary auth on top.
- The charger polls SBS registers ([[Standards/Smart Battery System (SBS)]]) before
  enabling the rail.
- Sniff/decode with [[Tools/Scripts/bms-smbus-decoder]] and a logic analyzer.

## Related Notes

- [[Standards/Smart Battery System (SBS)]]
- [[Standards/BMS Handshake Elimination]]
- [[Tools/Scripts/bms-smbus-decoder]]

## Tags

#standard #smbus #i2c #bms #ebike-firmware