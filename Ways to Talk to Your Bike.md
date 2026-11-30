---
title: Ways to Talk to Your Bike — Comms Methods & How to Identify Them
type: guide
tags: [comms, bus, can, uart, smbus, i2c, ble, swd, swim, bdm, jtag, how-to, plain-english]
date_created: "2026-12-01"
---

# 🔌 Ways to Talk to Your Bike

> **Different parts of an e-bike speak different languages.** Before you can
> sniff, dump, or flash anything, you have to figure out *which* language the
> part you're touching uses — then plug in the right adapter. This note is the
> decision guide: what each method is, how to spot it, and when to use it.
>
> **Plain-English version:** think of it like ports on a computer. USB, HDMI,
> audio jack — different jobs, different plugs. Your e-bike is the same, just
> with CAN, UART, SMBus and friends.

---

## The quick decision table

| You want to… | Which method | The tool | The note |
|---|---|---|---|
| Sniff/decode the motor↔display traffic | **CAN** (or CAN FD) | CANable / PCAN | [[06-Docs/Standards/CAN 2.0A-B Specification]] |
| Talk to a Bosch Smart System | **CAN FD** | CANable Pro | [[06-Docs/Standards/CAN FD Specification]] |
| Read a cheap display's debug log | **UART** | CH340 USB-TTL | (this note ↓) |
| Talk to the battery / charger chip | **SMBus / SBS** | Bus Pirate / Arduino | [[06-Docs/Standards/Smart Battery System (SBS)]] |
| Diagnose a scooter over Bluetooth | **BLE** | phone app + CFW | [[06-Docs/Standards/BLE (Scooter App Channel)]] |
| Read/write the controller's *firmware* | **SWD / SWIM / BDM / JTAG** | ST-Link / USBDM | [[05-Tools/Gadgets/ST-Link]] · [[02-Analysis/Notes/Brose]] |
| Ask the motor diagnostic questions | **UDS / ISO-TP (over CAN)** | can-utils + udsoncan | [[06-Docs/Standards/UDS (ISO 14229)]] |

---

## 1. CAN (Controller Area Network)

**What it is:** the standard "nervous system" of a modern e-bike. The motor,
display, battery, and controller all broadcast small messages to each other
over two twisted wires (CAN-H and CAN-L).

**How to spot it:** 2 wires, often labelled **CAN-H / CAN-L** (or "H" and "L").
On e-bikes it's usually **250 kbps** or **500 kbps**. On the motor-side
harness, a **5-pin square "house" HIGO connector** = CAN (see the HIGO rule below).

**The tool:** a USB-CAN adapter ([[05-Tools/Gadgets/usb-can-adapter]]) + Linux
`can-utils` ([[05-Tools/Scripts/can-sniffer]]).

**What you can do:** passively sniff traffic, decode signals with a DBC,
actively query nodes with UDS/OBD requests, and inject/replay frames where the
protocol gate is known or weak. Full workflow → [[CAN Bus Hands-On Guide]].

---

## 2. CAN FD (CAN with Flexible Data-rate)

**What it is:** a faster, bigger-payload version of CAN used by the **Bosch
Smart System** (2021+) and newer BES3 bikes. Up to 64-byte frames.

**How to spot it:** same two wires, but a plain CANable **can't decode it** —
you need a **CAN FD-capable** adapter.

**The tool:** CANable Pro (~$60) or PCAN-USB FD (~$250).

> ⚠️ This is the single most common gotcha: someone plugs a $20 CANable into a
> Bosch Smart System, sees nothing but errors, and assumes the bus is dead.
> It's just CAN FD — upgrade the adapter. → [[06-Docs/Standards/CAN FD Specification]]

---

## 3. UART (serial)

**What it is:** an older, simpler two-wire "chat" — one wire sends (TX), one
receives (RX), plus ground. Used by cheap displays and generic controllers for
debug logs and parameter reads.

**How to spot it:** 2 wires labelled **TX / RX** (or "T" / "R"). On the
motor-side harness, a **6-pin round HIGO connector** = UART (see HIGO rule).
Typical settings: **1200–9600 baud, 8N1**.

**The tool:** a CH340 (or CP2102) USB-to-TTL adapter (~$2). Wire TX↔RX, RX↔TX,
GND↔GND. **Never connect VCC to P+.**

**What you can do:** read debug output, send config commands, sometimes dump
config EEPROM. See [[05-Tools/Scripts/uart-baud-detector]] to auto-find the baud.

---

## 4. SMBus / I2C (and SBS — Smart Battery System)

**What it is:** the language batteries and chargers use. **SMBus** is a variant
of **I2C** (two wires: SDA data + SCL clock). **SBS** is the standard that sits
on top of it, defining what the battery reports (voltage, current, charge,
health, serial).

**How to spot it:** 2 wires labelled **SDA / SCL** (or "D" / "C"). Found on the
battery's connector — usually a 4-5 pin plug with +/-, data, and clock.

**The tool:** Bus Pirate v4, or an Arduino + I2C library. See
[[05-Tools/Gadgets/bus-pirate]].

**What you can do:** read battery stats, and (this is the good part) *intercept
the battery↔charger↔bike handshake* to enable third-party batteries. →
[[06-Docs/Standards/Smart Battery System (SBS)]] ·
[[06-Docs/Standards/BMS Handshake Elimination]]

---

## 5. BLE (Bluetooth Low Energy)

**What it is:** the wireless channel. Mostly scooters (Xiaomi M365, Ninebot)
use BLE for firmware updates and settings from a phone app.

**How to spot it:** no wires — a phone app pairs with it. The scooter exposes a
BLE service with write/notify characteristics.

**The tool:** a phone + a CFW app, or a BLE sniffer (nRF52 dongle) for
reversing the protocol. → [[06-Docs/Standards/BLE (Scooter App Channel)]]

**What you can do:** flash custom firmware (CFW), change settings, read
telemetry — all over Bluetooth, no cable.

---

## 6. The "chip-level" methods — reading/writing firmware

These are the ones that talk *directly to the chip's brain*, not to the bus.
They're how you actually dump or flash firmware:

| Method | Chip family | Used by | Tool |
|---|---|---|---|
| **SWD** | STM32 / GD32 / nRF52 (ARM) | Bafang, KT, VESC, many | ST-Link |
| **SWIM** | STM8 | TSDZ2, Kunteng | ST-Link |
| **BDM** | Freescale/NXP 16-bit (MC9S12) | Brose | USBDM / picopwner |
| **JTAG** | assorted | VESC dev, some MCUs | ST-Link / OpenOCD |

**How to spot it:** you're not looking for a bus — you're looking for **debug
pads** on the PCB (labelled SWDIO/SWCLK, or SWIM/RST, or BDM). Some chips
have **RDP (read-out protection)** that blocks dumping — that's a big part of
the "can/can't" in [[Limits — What You Can and Can't Do]].

---

## The HIGO connector rule (identify the bus from the plug)

This is the fastest way to know what you're dealing with *before* you even open
anything — count the pins on the **motor-side harness**:

| Connector | Pin count | Shape | It's |
|---|---|---|---|
| **6-pin** | 6 | round | **UART** (1200 baud, 8N1) — use a CH340 USB-TTL |
| **5-pin** | 5 | square "house" | **CAN** (250 kbps) — use a CANable |

- **UART wiring:** TX↔RX, RX↔TX, GND↔GND. **Never connect VCC to P+.**
- **CAN wiring:** CAN_H, CAN_L, GND, with **120 Ω termination**. Leave
  VCC/Ctrl and P+ unconnected.
- Bring up CAN with `ip link set can0 type can bitrate 250000; ip link set can0 up`,
  then check with `candump -L can0`.

---

## Which method do I need? (the short answer)

1. **Just want to watch what the bike says?** → CAN (or UART for cheap stuff).
2. **Want to change a battery/charger?** → SMBus/SBS (handshake work).
3. **Want to actually re-flash firmware?** → SWD/SWIM/BDM, depending on the chip.
4. **Scooter, no wires?** → BLE.

Full step-by-step for the CAN path → [[CAN Bus Hands-On Guide]].
What you can/can't achieve per brand → [[Limits — What You Can and Can't Do]].

---

## Related

- [[CAN Bus Hands-On Guide]] — the actual CAN sniff/decode/inject workflow
- [[Flashable Firmware Index]] — what firmware you can flash once you can talk to the chip
- [[Glossary]] — all the acronyms (CAN, UART, SMBus, SWD…) in one line
- [[00-Meta/MOCs/Tools Index]] — the full gear list

---

## Tags

#comms #bus #can #uart #smbus #i2c #ble #swd #swim #bdm #jtag #how-to #plain-english
