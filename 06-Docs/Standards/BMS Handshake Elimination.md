---
tags: [methodology, bms, handshake, bypass, third-party-battery, charger]
date_created: "{{date}}"
---

# BMS / Charger Handshake Elimination — Master Playbook

**Goal:** Make any e-bike accept third-party batteries and chargers by eliminating or
spoofing the smart-charger ↔ BMS handshake.

**Applies to:** Bosch, Shimano, Brose, Bafang, Yamaha, and any "smart" system.

---

## Why the handshake exists

Modern e-bike systems gate charging (and sometimes discharging) behind a proprietary
challenge between the **charger**, the **BMS**, and the **drive unit**. Purposes:

- **Cell-level safety** — charger needs cell voltage/temp before energizing the rail.
- **DRM / vendor lock-in** — Bosch/Shimano/Brose use auth so only their battery+charger
  pairs work, blocking third-party (cheaper) batteries and chargers.
- **Anti-counterfeit** — a cloned battery won't authenticate to the drive unit.

```
        SMART CHARGER                    BMS (in battery)              DRIVE UNIT
             |                               |                            |
             |  -- SMBus/I2C/CAN request -->  |                            |
             |  <-- cell V/T/SOC + auth ----- |                            |
             |  -- (valid handshake) -->      |  -- close charge FET ->    |
             |  === MAIN DC RAIL (36/48/52V) ==  |                            |
             |                               |  <-- CAN auth to motor ---> |
```

## The three strategies

### 1. Spoof the handshake (least invasive)

Emulate the BMS (or charger) messages with a $2 microcontroller so the *other* side
believes a genuine device is present.

- **BMS emulation:** an Arduino/STM32 sits on the SMBus/CAN lines, answers the charger's
  polls with valid voltage/temp/SOC/auth replies, and asserts the charge-enable bit.
- **Charger emulation:** if the *battery* refuses a third-party charger, emulate the
  genuine charger's handshake so the BMS closes its charge FET.

Tools: Arduino/STM32 + logic analyzer (capture first), then replay/spoof.

### 2. Bypass the BMS comms (hardware)

Drive the pack's charge/discharge MOSFETs directly, ignoring the smart comms entirely.

- Identify the charge FET (usually a pair of MOSFETs between C− and B−).
- Bypass the FET gate to the BMS enable line, or short C−/B− (careful — loses protection).
- Add a **dumb/generic BMS** (no handshake) in parallel or in place of the smart one.

### 3. Replace the BMS (cleanest for DIY packs)

Rip out the smart BMS, install a generic balancing BMS (e.g. Daly, JBD/Overkill Solar,
ANT) that outputs plain voltage and has no auth. Then:

- Wire the generic BMS's output to the bike's discharge connector.
- Bypass the drive unit's battery-auth by spoofing the expected CAN/UART "battery present"
  message, or (on bikes that just read voltage) do nothing — many aftermarket controllers
  (KT, VESC, TSDZ2) only read pack voltage and need zero handshake.

---

## Decision matrix by brand

| Brand | Handshake type | Easiest path | Difficulty |
|-------|----------------|--------------|------------|
| **TSDZ2** | none (voltage only) | just wire a generic pack | ★ |
| **KT / generic** | none | just wire it | ★ |
| **VESC** | none | just wire it | ★ |
| **Bafang** | UART/CAN battery comms | spoof the battery data line, or use a "dumb" Bafang-compatible pack | ★★ |
| **VOTOL / ASI / Kelly** | optional CAN BMS | disable CAN BMS in config; wire voltage-only | ★★ |
| **Bosch** | proprietary CAN + auth | BMS replace + emulate battery CAN ID, or tuning/bypass module | ★★★★ |
| **Shimano** | proprietary eTube + auth | BMS replace + emulate battery eTube message | ★★★★ |
| **Brose** | proprietary CAN + auth | BMS replace + emulate battery CAN ID | ★★★★ |
| **Yamaha** | proprietary comms | BMS replace + emulate battery comms | ★★★ |

---

## Generic procedure (spoof approach)

1. **Capture the handshake** — logic analyzer / CAN sniffer on the battery-comm lines
   while a *genuine* charger + battery pair is connected. Record every message.
2. **Identify the challenge/response** — diff messages across multiple power-cycles;
   look for a random-looking challenge and a deterministic-looking response.
3. **Determine if it's static or rolling** — replay the same capture; if it works every
   time, it's static (easy). If it changes, it's a rolling/CR auth (hard → extract key).
4. **Extract the key (rolling case)** — dump the BMS MCU (SWD/glitch if RDP-protected),
   locate the crypto (AES/HMAC), recover the key.
5. **Emulate** — Arduino/STM32 replays or computes the correct response on the bus.
6. **Verify** — confirm the charger closes the rail / drive unit accepts the battery.

## Generic procedure (BMS-replace approach)

1. **Open the pack**, note cell count (10S=36V, 13S=48V, 14S=52V) and chemistry.
2. **Remove the smart BMS**, keep the balance leads.
3. **Install a generic BMS** (Daly/JBD/ANT) with matching series count and current rating.
4. **Bypass drive-unit auth** — spoof the "battery present" CAN/UART frame, or confirm the
   controller only reads voltage (then nothing to do).
5. **Charger** — use a dumb CC/CV charger matched to pack voltage; no handshake needed.

## Tools

- [[Tools/Scripts/bms-smbus-decoder]]
- [[Tools/Scripts/can-sniffer]]
- [[Tools/Gadgets/bus-pirate]]
- [[Tools/Gadgets/logic-analyzer]]
- [[Tools/Gadgets/ST-Link]] (BMS MCU dump)

## Per-brand notes

- [[Analysis/Notes/Bafang]]
- [[Analysis/Notes/Bosch]]
- [[Analysis/Notes/Shimano]]
- [[Analysis/Notes/Brose]]
- [[Analysis/Notes/Yamaha]]
- [[Analysis/Notes/TSDZ2]]

## Tags

#bms #handshake #bypass #third-party-battery #charger #methodology