---
title: "BMS / SMBus Sniffing"
status: draft
tags: [tool, cheatsheet, reference, bms, i2c, smbus]
tool_name: "BMS / SMBus Sniffing"
category: "Protocol Analysis"
platform: "Linux"
install: "sudo apt install i2c-tools python3-smbus"
docs: "https://www.powerstream.com/SMBus.htm"
---

# BMS / SMBus Sniffing

**Category:** Protocol Analysis | **Platform:** Linux
**Install:** `sudo apt install i2c-tools python3-smbus`
**Docs:** https://www.powerstream.com/SMBus.htm

E-bike batteries use either a dumb voltage/thermistor interface or a smart
SMBus/I2C/UART/CAN BMS with a proprietary handshake. This is the toolkit to sniff,
decode, and ultimately spoof that handshake so third-party batteries and chargers work.

## The handshake problem (why this matters)

A "smart" charger talks to the BMS over SMBus/I2C or a vendor CAN/UART link. The BMS
reports cell voltages, temp, SOC, and a charge-enable flag; the charger only energizes
the main DC rail after a valid handshake. Bosch, Shimano, Brose, and Bafang all do a
variant of this. To use a third-party battery or charger you either:

1. **Spoof the handshake** — emulate the BMS messages with a microcontroller, or
2. **Bypass it** — drive the charge/discharge MOSFETs directly and ignore the comms, or
3. **Replace the BMS** — install a dumb/generic BMS with no handshake.

## Quick Reference

| Task | Command |
|------|---------|
| Scan I2C bus | `i2cdetect -y 1` |
| Dump I2C device | `i2cdump -y 1 0x0b` |
| Read SMBus register | `i2cget -y 1 0x0b 0x14` |
| Write SMBus register | `i2cset -y 1 0x0b 0x14 0xff` |
| Logic-analyzer capture | PulseView / sigrok (see below) |

## Wiring

```
Battery BMS SMBus/I2C (4 wires)          USB logic analyzer / Bus Pirate
------------------------------          ------------------------------
SDA  (data)  --------------------------  SDA / channel 0
SCL  (clock) --------------------------  SCL / channel 1
GND          --------------------------  GND
(+ main DC +/- goes to load, NOT the analyzer)
```

> **Bus Pirate (I2C):** `m 4` (I2C) → `(1)` 100kHz → `(1)` sniffer → watch traffic.

## Workflow Examples

### Example 1: Sniff a BMS SMBus handshake with sigrok/PulseView

```bash
# sigrok-cli capture 2 channels at 2MHz for 5s
sigrok-cli -d fx2lafw --channels 0-1 --samples 2M \
  --config samplerate=2000000 -o bms_handshake.sr
# open bms_handshake.sr in PulseView, add I2C decoder on D0/D1
```

### Example 2: Decode smart-battery (SBS) data with Python

```python
import smbus2, time
bus = smbus2.SMBus(1)
ADDR = 0x0b                      # typical smart-battery address
# SBS registers (Smart Battery Data spec)
while True:
    voltage = bus.read_word_data(ADDR, 0x09) / 1000.0   # mV -> V
    current = bus.read_word_data(ADDR, 0x0a) / 1000.0   # mA -> A (signed)
    temp    = bus.read_word_data(ADDR, 0x08) / 10.0 - 273.15
    print(f"V={voltage:.2f} I={current:.2f} T={temp:.1f}C")
    time.sleep(1)
```

### Example 3: Emulate a BMS handshake (third-party battery)

```c
// Arduino sketch: answer the charger's SMBus polls with a valid reply
#include <Wire.h>
#define BMS_ADDR 0x0b
void setup() { Wire.begin(BMS_ADDR); Wire.onRequest(onReq); Wire.onReceive(onRecv); }
void onReq() {
  uint8_t reg = last_reg;
  uint16_t val = 0;
  if (reg == 0x09) val = 42000;   // voltage 42.0V
  if (reg == 0x08) val = 2980;    // temp 25C
  if (reg == 0x0a) val = 2000;    // 2A charge current
  Wire.write((val >> 8) & 0xff); Wire.write(val & 0xff);
}
void onRecv(int n) { last_reg = Wire.read(); }   // charger asks a register
void loop() {}
```

## Tips & Gotchas

- **SBS is standard** (0x0b address, 0x08/0x09/0x0a/0x0d registers) — many BMS use it
  *underneath* a proprietary wrapper. Bosch/Shimano/Brose add auth, so SBS alone won't
  unlock them; you must capture and replay their proprietary challenge.
- **Don't connect a logic analyzer to the 36–52V main rail.** Only the SMBus/comm lines are
  3.3–5V. The main DC goes through the charge/discharge FETs, which you may need to drive
  separately to "dumb" the pack.
- **Auth:** high-end packs (Bosch) use a rolling/challenge-response. Static replay often fails;
  you need to extract the key from the BMS MCU (glitch/RDP bypass) or replace the BMS.
- **Charge-enable bit:** many BMS gate charging on a single bit in a status register. Find it
  by diffing register dumps with charger plugged vs unplugged, then force it with `i2cset`.

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[06-Docs/Standards/Smart Battery System (SBS)]]
- [[06-Docs/Standards/BMS Handshake Elimination]]
- [[05-Tools/Scripts/bms-smbus-decoder]]
- [[05-Tools/Workflows/BMS Protocol Reverse Engineering]]

## Tags

#tool #bms #i2c #smbus #handshake #cheatsheet
