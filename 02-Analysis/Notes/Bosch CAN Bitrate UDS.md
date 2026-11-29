---
title: "Bosch BMS — CAN Bitrate & UDS Diagnostics (verified 2026-11)"
status: draft
tags: [analysis, bosch, can, uds, bms, bitrate, handshake]
vendor: Bosch
evidence: cited
---

# Bosch BMS — CAN Bitrate & UDS Diagnostics (verified 2026-11)

> **Scope:** Corrections and additions to [[02-Analysis/Notes/Bosch]], established against primary captures (Endless Sphere, br-g/bosch-powerpack-diag). Supersedes the generic "250 kbit/s class" figure in the main note.

## 1. Bitrate by generation (capture-confirmed)

| System | Generation | Bitrate | Notes |
|--------|-----------|---------|-------|
| Classic Line | Gen 1 (~2011–2015) | **125 kbit/s** | Autobaud-locked; 500k = dead bus |
| PowerPack Frame 400 | BES2 (BDU365 / Purion) | **500 kbit/s** | BMS sleeps; needs keep-alive `0x061` payload `00` every ~0.5 s or it stops answering |
| Smart System | BES3 (2022+) | **CAN FD — 500k arbitration + 2M data** | 64-byte frames |

```bash
# BES3 Smart System (CAN FD) capture line, confirmed working:
sudo ip link set can0 up type can bitrate 500000 dbitrate 2000000 fd on \
     sample-point 0.73 dsample-point 0.7 listen-only on
```

Source: Endless Sphere "Reading a Bosch Classic Line / PowerPack (frame) battery over CAN — 125 kbit/s" (theo740) — https://endless-sphere.com/sphere/threads/reading-a-bosch-classic-line-powerpack-frame-battery-over-can-125-kbit-s-full-status-frame-decoded-no-motor-no-handshake.130973 · EMTB Forums Bosch+Garmin thread — https://emtbforums.com/threads/project-to-enable-bosch-garmin-integration.37793/page-7

## 2. Gen 1 (Classic Line) status frame — byte-exact decode

Standalone battery **broadcasts plaintext status every ~250 ms** with no motor and no handshake. 3 wires (CAN-H, CAN-L, GND) + 5 V on the enable pin to wake it.

Connector (frame battery, 5 contacts): Pin 1 CAN-L · Pin 2 +36 V · Pin 3 +5 V enable · Pin 4 GND · Pin 5 CAN-H.

### Frame `0x30` (status, 8 bytes)

| Byte | Meaning |
|------|---------|
| 0 | 0x00 (reserved) |
| 1 | 0xC8 (constant model/type ID, all packs) |
| 2 | Pack voltage, whole volts (BMS-internal, ±1) |
| 3 | Temperature °C |
| 4 | State of charge % |
| 5 | Charge LED bar count |
| 6 | 0x00 (reserved) |
| 7 | Fixed per-pack identifier (NOT a checksum — verified constant while B2–B5 change) |

Example (40.6 V, 5 bars, 26 °C): `00 C8 28 1A 5A 05 00 50` → 0x28=40 V, 0x1A=26 °C, 0x5A=90 %, 5 bars.

Frame `0x31`: mostly zeros; byte 1 is a 0/1 flag/variant.

> **Important:** `0x30`/`0x31` are **pure status broadcasts, no authentication**. Spoofing them makes the display happy (battery level, icons, mode +/− work) but **never enables assist** — that sits behind the 0x72/0x73 → 0x80/0x81 challenge-response. Confirmed by a user who got a display to power on with no OE battery and no assist.

Source: same Endless Sphere thread (theo740, verified across 6 packs + discharge run).

## 3. UDS over CAN on the BES2 BMS — a SECOND auth surface

The BES2 PowerPack BMS also speaks **UDS (ISO 14229) over CAN**, separate from the bike↔BMS handshake. This is the dealer-tool path, and it is its own locked door.

| UDS service | Purpose | Status |
|-------------|---------|--------|
| `10 03` | Extended diagnostic session | Free |
| `19` | ReadDTCInformation (fault codes) | **Free** — no auth needed |
| `27 11` | SecurityAccess — request seed | Returns **16-byte challenge** |
| `27 12` | SecurityAccess — send key | **Seed→key algorithm UNKNOWN / uncracked** |

- **Readable without auth:** fault codes (DTCs), pack temperature, pack voltage, SoC (passive).
- **Locked behind SecurityAccess (`NRC 0x33` securityAccessDenied):** charge-cycle count, total Ah discharged, min/max recorded temperatures.
- Example DTCs seen: `606011`, `655003`, `61000E` (first 3 digits = display code 606/655/610).

Source: br-g/bosch-powerpack-diag — https://github.com/br-g/bosch-powerpack-diag (Adafruit Feather M4 CAN + CircuitPython `canio`, 500 kbit/s, real dealer-session capture). Protocol detail: `docs/protocol.md` in that repo.

## 3a. UDS addressing & transport (ISO-TP)

| Role | Request ID | Response ID |
|------|-----------|-------------|
| BMS (battery) | `0x022` | `0x023` |
| Auxiliary endpoint | `0x020` | `0x021` |

- Transport = ISO-TP: single frame, or first-frame + flow control `30 10 05`.
- Extended session open (not auth, always succeeds):
  ```
  TX 022  02 10 03                 # DiagnosticSessionControl, extended
  RX 023  06 50 03 00 32 01 F4     # positive, P2/P2* timings
  ```
- Keep-alive: BMS sleeps; needs CAN `0x061` payload `00` every ~0.5 s or it stops answering.

## 3b. Full DID map (ReadDataByIdentifier 0x22)

```
TX 022  03 22 04 15       # read DID 0x0415
RX 023  04 62 04 15 62    # 0x62 = 98 % SOC
```

| DID | Meaning | Format | Access |
|-----|---------|--------|--------|
| `0x0415` | SOC | `data[0]` = % | **locked** (NRC 0x33) |
| `0x0433` | current temperature | u16 BE centiKelvin | **locked** |
| `0x0222` | max temperature (history) | u16 BE centiKelvin | **locked** |
| `0x0224` | min temperature (history) | u16 BE centiKelvin | **locked** |
| `0x0313` | life counter, high word | u16 BE | **locked** |
| `0x0312` | life counter, low word | u16 BE | **locked** |
| `0x0315` | total Ah (precise) | — | **locked** |
| `0x0501` | status indicator | `data[0]` (e.g. `0xA1`) | **readable** |
| `0x0210` | Ah candidate (on `0x020/0x021`) | u16 BE (`0x09C4`=2500) | readable in capture |

## 3c. DTC decode (service 0x19, no auth)

```
TX 022  06 19 04 60 60 11 FF   # DTC extended record, 606011, record FF
TX 022  03 19 02 08            # reportDTCByStatusMask, mask 0x08 = confirmed
```

| DTC | Display code | Bosch text |
|-----|--------------|-----------|
| `606011` | 606 | External battery fault: check wiring |
| `655003` | 655 | Multiple battery pack faults |
| `61000E` | 610 | Battery pack voltage error |

DTC → display code: first 3 digits (`606011` → 606). Last 3 = undocumented sub-code. Status byte `0x69` = testFailed+confirmed+failedSinceLastClear+notCompletedThisCycle; `0x68` = stored, not active. Availability mask `0x7B`.

## 3d. NRCs seen

| NRC | Meaning |
|-----|---------|
| `0x31` | requestOutOfRange — DID/record not supported in context |
| `0x33` | securityAccessDenied — known DID, needs 0x27 key |

## 4. Consolidation: Bosch has TWO independent 16-byte auth doors

| Door | Challenge | Answer | Status |
|------|-----------|--------|--------|
| Bike ↔ BMS (assist enable) | 0x72/0x73 (two frames) | 0x80/0x81 (two frames) | **Uncracked** — answer-generation unsolved (May 2026) |
| Dealer tool ↔ BMS (history DIDs) | UDS `27 11` seed (16 bytes) | UDS `27 12` key | **Uncracked** — seed→key unsolved (Nov 2026) |

Both are **authentication, not encryption** — the status/telemetry data flows plaintext; only the *answer* and the *protected DIDs* are gated. This is a key distinction: there is no published evidence that the BES3 Smart System encrypts its CAN payloads (AES-CTR etc. is **not** confirmed — do not state it as fact).

## References
- https://github.com/br-g/bosch-powerpack-diag
- https://endless-sphere.com/sphere/threads/reading-a-bosch-classic-line-powerpack-frame-battery-over-can-125-kbit-s-full-status-frame-decoded-no-motor-no-handshake.130973
- https://github.com/gregyedlik/handshake/issues/6 (br-g's UDS SecurityAccess finding)
- https://github.com/gregyedlik/handshake/issues/5 (CTRL-ALT-UP: SEEDKEY parallels in automotive ECUs)
- https://open-battery.org/docs/bosch/smart-system/authentication/
