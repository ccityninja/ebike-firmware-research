---
title: "UART Baud Detector"
status: draft
tags: [tool, cheatsheet, reference, firmware, uart, baud]
tool_name: "UART Baud Detector"
category: "Protocol Analysis"
platform: "Linux"
install: "logic analyzer + sigrok, or Python pyserial"
---

# UART Baud Detector

**Category:** Protocol Analysis | **Platform:** Linux
**Install:** `pip install pyserial`

Reverse-engineering e-bike UART buses (Bafang display 1200 baud, TSDZ2 VLCD 9600,
KT LCD 9600) starts with identifying the baud rate. Two approaches: hardware capture
or software auto-baud.

## Method 1: Logic analyzer (best)

Capture the bus at high sample rate, then measure the shortest bit time:

```bash
sigrok-cli -d fx2lafw --channels 0 --samples 2M --config samplerate=1MHz -o uart.sr
# in PulseView: measure shortest pulse width (1 bit) → baud = 1/bit_time
# e.g. 833µs → 1200 baud; 104µs → 9600 baud
```

## Method 2: Python auto-baud (when you can read the line)

```python
import serial
for baud in [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200]:
    try:
        s = serial.Serial('/dev/ttyUSB0', baud, timeout=0.3)
        data = s.read(64)
        # valid text or sane byte stream = likely baud
        if any(0x20 <= b < 0x7f for b in data):
            print(f"baud {baud}: {data[:32]!r}")
    except: pass
```

## Known e-bike baud rates

| System | Bus | Baud | Format |
|--------|-----|------|--------|
| Bafang display↔controller | UART | **1200** | 8N1 |
| TSDZ2 VLCD5/6 display | UART | 9600 | 8N1 |
| KT-LCD3 display↔controller | UART | 9600 | 8N1 |
| Bafang BESST / config cable | UART | 1200 (some 9600) | 8N1 |
| STM32 ROM bootloader | UART | auto (starts 0x7F) | 8E1 |

## Tips & Gotchas

- **Bafang's 1200 baud is unusual** — many assume 9600 and fail. Always measure.
- **8N1 vs 8E1:** the STM32 ROM bootloader uses 8E1 (even parity); most e-bike app
  protocols are 8N1.
- **Idle high:** confirm the line idles high (recessive) before the start bit; if it
  idles low you may be inverted or on the wrong line.

## Related Notes

- [[05-Tools/Gadgets/logic-analyzer]]
- [[05-Tools/Scripts/can-sniffer]]
- [[02-Analysis/Notes/TSDZ2]]

## Tags

#tool #uart #baud #protocol #cheatsheet
