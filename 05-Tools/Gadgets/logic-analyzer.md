---
title: "Logic Analyzer (sigrok / PulseView)"
status: draft
tags: [tool, gadget, logic-analyzer, protocol]
tool_name: "Logic Analyzer (sigrok/PulseView)"
category: "Protocol Analysis Hardware"
platform: "Cross-platform"
install: "sudo apt install sigrok pulseview"
docs: "https://sigrok.org/"
---

# Logic Analyzer (sigrok / PulseView)

**Category:** Protocol Analysis Hardware | **Platform:** Cross-platform
**Install:** `sudo apt install sigrok pulseview`
**Docs:** https://sigrok.org/

A $10 USB logic analyzer (8-ch, 24MHz "Saleae clone" / fx2lafw) + sigrok decodes UART,
I2C, SMBus, SPI, CAN, and 1-Wire. This is how you reverse the Bafang/TSDZ2/KT UART
protocols and the BMS SMBus handshake at the byte level.

## Quick Reference

| Task | Command |
|------|---------|
| Capture 2 channels 5s | `sigrok-cli -d fx2lafw --channels 0-1 --samples 5M -o cap.sr` |
| Capture with triggers | `sigrok-cli -d fx2lafw --triggers 0=r --samples 1M -o cap.sr` |
| Decode UART (CLI) | `sigrok-cli -i cap.sr -P uart:baudrate=9600 -A uart` |
| Decode I2C (CLI) | `sigrok-cli -i cap.sr -P i2c -A i2c` |
| List devices | `sigrok-cli --scan` |

## Wiring

```
USB logic analyzer (fx2lafw)         target
-----------------------------       --------
CH0  ------------------------------  UART TX / SDA
CH1  ------------------------------  UART RX / SCL
GND  ------------------------------  GND
(never connect to the 36–52V main rail)
```

## Workflow Examples

### Example 1: Decode the Bafang/TSDZ2 display↔controller UART

```bash
# Bafang display bus is usually 1200 baud (!), TSDZ2 VLCD is 9600
sigrok-cli -d fx2lafw --channels 0-1 --samples 2M \
  --config samplerate=1MHz -o bafang_uart.sr
# in PulseView: add UART decoder, set baudrate, read the packets
```

### Example 2: Decode the BMS SMBus handshake

```bash
sigrok-cli -d fx2lafw --channels 0-1 --samples 2M \
  --config samplerate=2MHz -o bms.sr
sigrok-cli -i bms.sr -P i2c -A i2c
# look for the 0x0b device address and register reads
```

## Tips & Gotchas

- **Baud rate surprises:** Bafang display UART is 1200 baud; TSDZ2 is 9600; KT is 9600.
  Capture first, then let PulseView auto-baud or try common rates.
- **Voltage levels:** logic analyzers are 3.3–5V. Most e-bike comm lines are 3.3V — fine.
  Do NOT probe the battery main rail or any 36V+ node.
- **Sample rate vs baud:** sample at ≥10× the baud to decode cleanly (1200 baud → ≥12kHz;
  but sample higher for glitch-free edges).
- **Triggering:** trigger on the idle→start-bit falling edge (`--triggers 0=f`) to catch
  the first byte of a burst.

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[05-Tools/Scripts/bms-smbus-decoder]]
- [[05-Tools/Gadgets/bus-pirate]]

## Tags

#tool #logic-analyzer #sigrok #protocol #cheatsheet
