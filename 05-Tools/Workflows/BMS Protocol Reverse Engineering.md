---
title: "Workflow — BMS Protocol Reverse Engineering"
status: draft
tags: [workflow, bms, smbus, i2c, can, uart, reverse-engineering]
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/BMS Handshake Elimination]]"
  - "[[06-Docs/Standards/Smart Battery System (SBS)]]"
  - "[[06-Docs/Standards/SMBus 2.0-3.0]]"
  - "[[05-Tools/Workflows/Firmware Extraction]]"
---

# Workflow — BMS Protocol Reverse Engineering

**Goal:** Decode a battery's BMS ↔ charger ↔ drive-unit handshake so you can spoof it or eliminate it (third-party batteries/chargers).

> **The method in one sentence.** Capture the genuine exchange, diff it across cycles to separate *challenge* from *response* from *telemetry*, test whether it's replayable, and if not, extract the key from the BMS MCU and reimplement. Everything below is that sentence, expanded into procedure with the actual commands.

---

## Step 0 — Scope the target (before touching a wire)

Ask three questions and write the answers down:

1. **Which gate am I attacking?** The *charger↔BMS* gate (third-party charger) or the *BMS↔drive-unit* gate (third-party battery)? They're different buses and different protocols — see [[06-Docs/Standards/BMS Handshake Elimination]] §2.
2. **Is there even a handshake?** Probe the battery connector. 2 pins (B+/B−) = voltage-only, *there is nothing to reverse* — TSDZ2/KT/VESC. 3+ pins with a thin data line = handshake present.
3. **What's the value of the target?** A $50 generic pack with a static handshake is a 20-minute job; a Bosch/Brose/Panasonic keyed pack is a multi-day key-extraction. Decide effort accordingly.

---

## Step 1 — Identify the bus (electrically)

| Signal signature | Bus | Sniff tool |
|---|---|---|
| 2-wire, both idle-high, clocked at 100 kHz | SMBus/I²C | [[05-Tools/Scripts/bms-smbus-decoder]] |
| 2-wire differential, ~2.5 V idle, 60 Ω across | CAN | [[05-Tools/Scripts/can-sniffer]] |
| 1-wire data, idle-high, 2400/9600 baud | UART | [[05-Tools/Gadgets/logic-analyzer]] |
| 2-wire, odd modulation, looks analog | Shimano BPSK | MSO/SDR ([[02-Analysis/Notes/Shimano]] §3) |

**How to identify without a scope:** check for the 60 Ω CAN termination (tells you it's CAN), look for a pull-up (tells you it's SMBus/UART), and check the idle level. Then confirm with a logic analyzer — never guess the bus, it wastes a whole session.

---

## Step 2 — Capture the handshake (the genuine pair)

Connect a **genuine** battery + charger + drive unit, and capture the *full power-on exchange*, not just the first frame. Record timestamps.

```bash
# CAN
candump -tz -e can0 > handshake_can.log        # -tz = timestamp, -e = extended IDs

# UART via logic analyzer
sigrok-cli -d <la> --channels D0,D1 --config samplerate=2m \
  -P uart:baudrate=2400:rx=D0 -A uart=tx > handshake_uart.log

# SMBus via logic analyzer
sigrok-cli -d <la> --channels D0,D1 --config samplerate=1m \
  -P i2c:scl=D0:sda=D1 -A i2c=address-read:i2c=address-write:i2c=data-read:i2c=data-write
```

**Capture multiple power cycles** (5–10). The *differences between cycles* are the gold — they separate the random challenge from the deterministic response.

---

## Step 3 — Map the messages (classify every frame)

For each message, classify it into one of three buckets:

| Bucket | Signature | Meaning |
|---|---|---|
| **Telemetry** | changes slowly, looks like V/temp/SOC | the free, open state (see SBS register map) |
| **Challenge** | **random-looking, changes every cycle** | the nonce the host sends |
| **Response** | deterministic, but *changes with the challenge* | the computed auth |

```bash
# Diff two cycles — the changing bytes are challenge + response, the stable ones telemetry
sort cycle1.log > a.txt; sort cycle2.log > b.txt
diff a.txt b.txt | head -50
```

**Worked example (Panasonic classic, from [[02-Analysis/Notes/Panasonic]] §7):**

```
Challenge (B2): FF FF 14 B2 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 3A
Response (D2):  FF FF 14 D2 F9 33 FF A6 C6 6B 39 26 EF 82 BB 6E DF 63 08 05 8E 96 96 D2 44
```

The 20-byte payload after `D2` is the HMAC response; the 20 zero bytes after `B2` are the challenge. The length `0x14` = 20 bytes is the tell that it's a 160-bit hash (SHA-1/HMAC).

---

## Step 4 — Static vs rolling (the fork in the road)

**Replay the *same* capture** against the target. Two outcomes:

- **Accepted every time** → **static** auth. It's a fixed response (or a simple checksum). Spoof by replay. Trivial.
- **Rejected** → **rolling / keyed** auth (HMAC, AES, or challenge-response). You must extract the key (§5).

```bash
# CAN replay of a captured static handshake
cat captured_frames.txt | while read id data; do
  cansend can0 ${id}#${data}
done
```

**The quick static test** also catches the most common vendor trick: a "challenge" that's actually a fixed ID/serial, with a response that's a fixed checksum over it. Many "smart" batteries are this weak — don't over-engineer a key extraction when it's just a CRC.

---

## Step 5 — Extract the key (rolling case)

1. **Dump the BMS MCU** — see [[05-Tools/Workflows/Firmware Extraction]]. This is where the key lives.
2. **Find the crypto** — [[05-Tools/Workflows/Static Analysis]], searching for AES S-box / SHA-1 constants / CRC tables.
3. **Recover the key** — high-entropy 16/20-byte region near the crypto constants.
4. **Reimplement** — HMAC/AES/CRC on an Arduino/STM32, wire to the bus, answer challenges.

**The strategic distinction (from the playbook §7):** crypto is strong, *storage is the weak link*. Panasonic's HMAC-SHA1 is unbroken, but the key sits in an unhardened Renesas M37512 flash → dumpable with a $20 programmer. Bosch/Shimano keep the same-class key behind RDP → you must glitch or side-channel. Same crypto, different attack.

---

## Step 6 — Emulate / bypass (the end state)

| Approach | When | Result |
|---|---|---|
| **Emulate** the missing side | you can compute/answer the auth | third-party charger *or* battery works |
| **Bypass the FET** | you can open the pack | drive charge/discharge MOSFETs directly |
| **Replace the BMS** | you want a clean DIY pack | generic Daly/JBD/ANT BMS, no auth |

The full decision matrix and per-brand table is in [[06-Docs/Standards/BMS Handshake Elimination]] §9. This workflow produces the *input* (the decoded protocol); the playbook is the *decision* on how to use it.

---

## Step 7 — Document (so it's reproducible)

Capture and keep, for every target:

1. The raw capture logs (all cycles, timestamped).
2. The classified frame table (ID/address → meaning → evidence).
3. The static-vs-rolling verdict + the replay test result.
4. If keyed: the extracted key, the algorithm, and a note on *where* it was found in flash.

Without this, the whole exercise has to be redone next time the pack is touched.

---

## Pitfalls (the ones that actually bite)

- **Wrong bus identification** — assuming CAN when it's SMBus (or vice versa). Confirm electrically, not by looking at the connector.
- **Capturing only one cycle** — you can't separate challenge from response without a diff.
- **Replaying into a *live* battery in a bike** — use a bench harness; a malformed frame can trip the BMS's protection FET and brick the pack.
- **Confusing a CRC with crypto** — a 16-bit checksum response is *not* a keyed MAC; check the response length (8 bytes = truncated MAC, 16 = AES, 20 = SHA-1/HMAC, 2 = CRC).

---

## Next

- [[06-Docs/Standards/BMS Handshake Elimination]] — the decision matrix
- [[05-Tools/Workflows/Firmware Extraction]] — when the auth is rolling
- [[05-Tools/Workflows/Static Analysis]] — finding the crypto in flash

## Tags

#workflow #bms #smbus #i2c #can #uart #reverse-engineering #ebike-firmware
