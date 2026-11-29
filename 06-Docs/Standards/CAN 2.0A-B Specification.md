---
title: "CAN 2.0A/B Specification (ISO 11898)"
status: reference
tags: [standard, protocol, can, communication, data-link]
protocol_name: "CAN 2.0A/B (ISO 11898)"
layer: "data-link"
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/CAN FD Specification]]"
  - "[[06-Docs/Standards/ISO 11898]]"
  - "[[06-Docs/Standards/UDS (ISO 14229)]]"
  - "[[05-Tools/Scripts/can-sniffer]]"
---

# CAN 2.0A/B Specification (ISO 11898)

**Protocol:** Controller Area Network | **Layer:** Data-Link
**Standard:** ISO 11898-1 (data-link) + ISO 11898-2 (high-speed physical)
**Frames:** CAN 2.0A (11-bit ID), CAN 2.0B (29-bit extended ID)

> **Why this matters.** CAN is the bus under **Bosch, Brose, Shimano, VOTOL, ASI, Kelly, and Panasonic-FIT** drive systems. It connects drive unit, display, battery/BMS, and sensors on one multi-master wire. Every node sees every frame; IDs encode priority + meaning. Reverse-engineering an e-bike's CAN is the single highest-yield first step — it's *not* encrypted (the payloads are plaintext even when the *auth* is keyed).

---

## 1. The physical layer (ISO 11898-2, high-speed CAN)

| Parameter | Value |
|---|---|
| Signaling | **Differential** — CAN-H vs CAN-L (twisted pair) |
| Dominant/recessive | **0 = dominant** (CAN-H pulled high, CAN-L pulled low), 1 = recessive |
| Termination | **120 Ω at each end** (so ~60 Ω across the bus) |
| Bit rates | 125 k, 250 k, 500 k, 1 M — **e-bikes: 250 k or 500 k** |
| Max nodes | 30 (practical), 64 (spec) |
| Voltage | dominant ~2 V differential; recessive ~0 V |

**The two things that bite you on e-bikes:**
1. **Termination** — a bench harness without the 120 Ω resistors won't talk. A CANable/SN65HVD230 with onboard termination is the fix.
2. **Bit rate** — Bosch/Brose/Shimano use 250 k or 500 k; if you sniff at the wrong rate you get nothing but error frames. Try 500 k first (FIT is fixed at 500 k), then 250 k.

---

## 2. Frame format (CAN 2.0B extended — the one e-bikes use)

```
+------+-------------+-----+----+------+------+------+------+------+------+------+
| SOF  | 29-bit ID   | SRR |IDE | r0   | 4-bit | 0–8B | CRC  | ACK  | EOF  | IFS  |
| (1)  | (11+18 bits)| (1) |(1) | (1)  | DLC   | data | (15) | (2)  | (7)  | (3)  |
+------+-------------+-----+----+------+------+------+------+------+------+------+
```

- **SOF** = single dominant bit (start of frame).
- **29-bit ID** = 11-bit base + SRR/IDE + 18-bit extension. This is where all the vendor semantics live (§4).
- **DLC** = 4-bit data length code (0–8 bytes; CAN FD extends to 64 — see [[06-Docs/Standards/CAN FD Specification]]).
- **CRC-15** protects the frame; **ACK** = any node pulls dominant to acknowledge.
- **No source/destination addresses in the header** — addressing is *in the ID*, and it's broadcast. That's the core of how to reverse it.

---

## 3. The two ID types — and how to tell them apart

- **Standard (11-bit) IDs** `0x000–0x7FF` — used by **CANopen (CiA 301)**, J1939, and the FIT stack. Clean, human-readable.
- **Extended (29-bit) IDs** `0x00000000–0x1FFFFFFF` — used by **Bosch, Brose, Shimano** for proprietary addressing. The 29 bits encode **priority + source + destination + message type**.

**Telling them apart in a capture:** extended frames have the IDE bit set. In `candump` output, standard IDs print as `123`, extended as `18F00A2C` (or with `X` suffix in some tools). If you see big IDs like `0x18FF50E5` it's extended/J1939-style; small `0x601` is CANopen.

---

## 4. How vendors use the ID space

| Vendor | ID type | Pattern |
|---|---|---|
| **Bosch** | Extended | proprietary; drive unit is bus master; IDs encode module+message |
| **Brose** | Extended | proprietary CAN, OEM-locked |
| **Shimano** | Extended | eTube protocol over CAN (EP800 IDs 0x0d/0x1a/0x26/0x3f) |
| **Panasonic FIT** | Standard (11-bit) | **CANopen** CiA 301 — node-ID in the low bits |
| **VOTOL** | Standard | J1939-like, documented in VOTOL software |
| **ASI** | Standard/Extended | configurable via BACDoor |
| **Kelly** | Standard | KDS-configurable |
| **Bafang (newer)** | Extended | 29-bit, plaintext (speed byte at 0x05103203) |

---

## 5. Reverse-engineering an e-bike CAN bus (the workflow)

1. **Sniff** with [[05-Tools/Scripts/can-sniffer]] at 500 k (then 250 k). `candump -L any` logs all frames to a file.
2. **Group by ID** — sort frames, find the *periodic* ones (status telemetry: speed, SoC, torque) vs *event* ones (button presses, errors) vs *command/response* pairs (auth).
3. **Correlate bytes to physical events** — ride/throttle/brake on a bench rig and watch which byte changes. The speed byte is usually obvious (it climbs with wheel speed).
4. **Inject test frames** — `cansend` a suspected command and watch the response. On a bench harness (not a live bike) this is safe and confirms function.
5. **Document** — build the ID map (this is what the [[00-Meta/MOCs/Standards]] and per-brand notes capture).

**Worked example — Bafang speed limit (from the Bafang note):**

```
candump:  can0  0x05103203   [8]  00 00 C4 09 00 00 00 00   (25 km/h — C4 09)
change to:                           00 00 70 17 00 00 00 00   (60 km/h — 70 17)
```

The speed limit lives as a 16-bit value in bytes 2–3 of frame `0x05103203`. No encryption — you just rewrite it. That's the *normal* situation on e-bike CAN; the crypto (where it exists) is confined to *auth* frames, not the telemetry.

---

## 6. CANopen vs J1939 vs proprietary (which are you looking at?)

| Layer | CANopen (CiA 301) | J1939 | Proprietary (Bosch/Brose/Shimano) |
|---|---|---|---|
| ID | 11-bit, node-ID | 29-bit, PGN | 29-bit, vendor-defined |
| Addressing | NMT/SDO/PDO | source+destination addr | priority+module+msg |
| Payload semantics | published OD | published SPN/PGN | **reverse-engineer** |
| Docs | **open** (CiA) | **open** (SAE) | closed |
| e-bike example | FIT, ASI, VOTOL | VOTOL/Kelly (J1939-ish) | Bosch/Brose/Shimano |

**Strategic point:** if the bus is CANopen (FIT) or J1939, the payload semantics are *published* — you just read the spec. If it's proprietary (Bosch/Brose/Shimano), you reverse-engineer. That's why the FIT world (§3 of the Panasonic note) is so much easier than Bosch.

---

## 7. Tools

- Sniff/decide: [[05-Tools/Scripts/can-sniffer]] (`candump`/`cansend`, SocketCAN)
- Hardware: [[05-Tools/Gadgets/usb-can-adapter]] (CANable/SN65HVD230/MCP2515)
- Higher layer: `python-can` + `canopen` (FIT/J1939 decode), Wireshark's CAN dissector

---

## Related Notes

- [[06-Docs/Standards/CAN FD Specification]] — Bosch Smart System (64-byte frames)
- [[06-Docs/Standards/ISO 11898]] — physical + data-link detail
- [[06-Docs/Standards/UDS (ISO 14229)]] — diagnostics on top of CAN
- [[05-Tools/Scripts/can-sniffer]]
- [[00-Meta/MOCs/Standards]]

## Tags

#protocol #can #data-link #standard #canopen #j1939 #ebike-firmware
