---
title: "Bus Pirate"
status: draft
tags: [tool, gadget, bus-pirate, i2c, uart, spi]
tool_name: "Bus Pirate"
category: "Protocol Analysis Hardware"
platform: "Cross-platform"
install: "screen /dev/ttyUSB0 115200"
docs: "https://dangerousprototypes.com/docs/Bus_Pirate"
---

# Bus Pirate

**Category:** Protocol Analysis Hardware | **Platform:** Cross-platform
**Install:** `screen /dev/ttyUSB0 115200`
**Docs:** https://dangerousprototypes.com/docs/Bus_Pirate

The Bus Pirate is a universal serial interface — it can speak UART, I2C, SPI, 1-Wire,
and sniff them all. Handy for BMS SMBus probing and e-bike UART buses when a logic
analyzer is overkill.

## Quick Reference

| Task | Command (in BP terminal) |
|------|--------------------------|
| Enter I2C mode | `m 4` → `(1)` (software) → `(1)` 100kHz |
| I2C scan | `(1)` (7-bit scan) |
| I2C sniffer | `(1)` (sniffer, live) |
| Enter UART mode | `m 3` → baud (e.g. 9600) |
| UART sniff | `(2)` (live monitor) |
| Enter SPI mode | `m 5` |
| Raw 2-wire | `m 2` |

## Wiring (I2C to a BMS)

```
Bus Pirate                    BMS / SMBus
----------                    -----------
MOSI (brown)  ---------------  SDA
CLK  (gray)   ---------------  SCL
GND  (black)  ---------------  GND
3.3V / 5V     ---------------  (only if target unpowered)
```

## Workflow Examples

### Example 1: Scan a BMS I2C bus

```
> m 4      # I2C
> 1        # software mode
> 1        # 100kHz
> 1        # 7-bit address scan
# returns e.g. 0x0B (smart battery) present
```

### Example 2: Sniff the BMS SMBus handshake

```
> m 4 1 1
> 1        # sniffer
# watch reads/writes scroll as charger negotiates
```

## Tips & Gotchas

- **Voltage:** set the BP pull-up voltage to match the bus (3.3V for most BMS).
- **SMBus is I2C-compatible** at 100kHz — Bus Pirate I2C mode works directly.
- **Don't hot-plug** on a live pack; connect GND first, then signals.
- **Bus Pirate v3.6 vs v4:** v4 has a USB-C and better buffering; v3.6 clones are $10.

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[05-Tools/Scripts/bms-smbus-decoder]]
- [[05-Tools/Gadgets/logic-analyzer]]

## Tags

#tool #bus-pirate #i2c #uart #hardware #cheatsheet
