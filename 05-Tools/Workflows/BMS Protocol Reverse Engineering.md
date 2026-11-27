---
tags: [workflow, bms, smbus, i2c, can, reverse-engineering]
date_created: "{{date}}"
---

# Workflow — BMS Protocol Reverse Engineering

**Goal:** Decode a battery's BMS ↔ charger ↔ drive-unit handshake so you can spoof
it or eliminate it (third-party batteries/chargers).

## Step 1 — Identify the bus

| Signal | Bus | Tool |
|--------|-----|------|
| 2-wire SDA/SCL @ 100kHz | SMBus/I2C | [[Tools/Scripts/bms-smbus-decoder]] |
| 2-wire differential | CAN | [[Tools/Scripts/can-sniffer]] |
| 1-wire data @ 2400/9600 | UART | [[Tools/Gadgets/logic-analyzer]] |
| Proprietary 2-wire (Shimano BPSK) | custom | MSO/SDR (Shimano note §3) |

## Step 2 — Capture the handshake

- With a **genuine** battery + charger pair connected, capture the full power-on
  exchange (logic analyzer / CAN sniffer). Record every message with timestamps.

## Step 3 — Map the messages

- Group by ID/address. Diff across multiple power cycles.
- Identify: (a) the **challenge** (random-looking, changes each cycle), (b) the
  **response** (deterministic-looking), (c) status telemetry (voltage/temp/SOC).

## Step 4 — Determine static vs rolling

- **Replay** the same capture. If the charger/drive-unit accepts it every time →
  static (easy, spoof by replay).
- If it's rejected → rolling/CR auth → extract the key.

## Step 5 — Extract the key (rolling case)

1. Dump the BMS MCU ([[Workflows/Firmware Extraction]]).
2. [[Workflows/Static Analysis]] to find the crypto (AES/HMAC/CRC).
3. Recover the key from flash.

## Step 6 — Emulate / bypass

- **Emulate** the BMS/charger with an Arduino/STM32 (see the Arduino spoof sketch in
  [[Tools/Scripts/bms-smbus-decoder]]).
- **Or bypass** entirely: drive the charge/discharge MOSFETs directly, or install a
  dumb generic BMS (Daly/JBD/ANT).

See the master playbook: [[Standards/BMS Handshake Elimination]].

## Tags

#workflow #bms #smbus #i2c #can #reverse-engineering #ebike-firmware
