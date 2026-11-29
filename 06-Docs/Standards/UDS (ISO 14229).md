---
title: "UDS — Unified Diagnostic Services (ISO 14229)"
status: reference
tags: [standard, protocol, uds, diagnostic, iso, seed-key, security-access, flashing]
protocol_name: "UDS (ISO 14229)"
layer: "application"
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]]"
  - "[[06-Docs/Standards/ISO 11898]]"
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Brose]]"
---

# UDS — Unified Diagnostic Services (ISO 14229)

**Protocol:** UDS | **Layer:** Application (transport over CAN = ISO 15765-2 / ISO-TP)
**Standard:** ISO 14229-1 | **The flashing gatekeeper for Bosch & Brose drive units**

> **Why this matters.** UDS is the diagnostic protocol automotive (and now e-bike) ECUs expose to a dealer tool. Bosch DiagnosticTool and the Brose service tool talk **UDS over CAN** to read/clear faults, read parameters, and — critically — **flash firmware**. The `0x27 SecurityAccess` seed/key exchange is the *actual gatekeeper* on firmware flashing. If you want to reflash a Bosch/Brose drive unit, this is the protocol you must defeat.

---

## 1. The transport — ISO-TP (ISO 15765-2)

UDS messages are longer than a single 8-byte CAN frame, so they're carried by **ISO-TP**, which segments and reassembles. See [[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]] for the segmentation detail. Key facts:

- **Diagnostic request IDs** are typically `0x7E0` (tester→ECU) with response `0x7E8`, or the 29-bit J1939-style equivalents — but e-bike vendors often use **proprietary extended IDs**. You must capture the vendor's ID pair first.
- The first byte of a UDS payload is the **SID** (service ID).

---

## 2. The service map (the SIDs you'll actually hit)

| SID | Service | Use on e-bikes |
|---|---|---|
| `0x10` | DiagnosticSessionControl | enter **default (01) / extended (03) / programming (02)** session |
| `0x27` | **SecurityAccess** | **unlock (seed/key) for protected functions — the flashing gate** |
| `0x22` | ReadDataByIdentifier | read a DID (parameter) |
| `0x2E` | WriteDataByIdentifier | write a DID |
| `0x2F` | InputOutputControlByIdentifier | drive an actuator |
| `0x19` | ReadDTCInformation | read fault codes (Bosch fault 591 etc.) |
| `0x14` | ClearDiagnosticInformation | clear faults |
| `0x34` | RequestDownload | start firmware download |
| `0x36` | TransferData | send firmware blocks |
| `0x37` | RequestTransferExit | end download |
| `0x3E` | TesterPresent | keep the session alive (else ECU drops out) |
| `0x11` | ECUReset | reboot into new firmware |

**Session gating:** most protected services (0x27 unlock, 0x34 flash) are only available in the **programming (02)** or **extended (03)** session. You must `0x10 02` first.

---

## 3. SecurityAccess (0x27) — the seed/key exchange, in detail

The `0x27` service is a two-step unlock:

```
Tester (dealer tool)                          ECU (drive unit)
      │── 0x27 01 ────────────────────────────►│   (request seed, sub-function 01 = odd/request)
      │◄─ 0x67 01  <4-byte seed> ──────────────│   (ECU returns a random seed)
      │── 0x27 02  <4-byte key> ──────────────►│   (tester computes key = f(seed, secret))
      │◄─ 0x67 02 ────────────────────────────│   (0x67 02 = unlock OK; 0x7F 27 35 = wrong key)
```

- **Seed** is a (pseudo)random number from the ECU.
- **Key** = `f(seed, secret_algorithm, secret_key)`. The algorithm + key are burned into the ECU firmware.
- **Sub-functions:** `0x01` = request seed, `0x02` = send key. (Some ECUs use `0x03/0x04` for a second security level.)
- **Negative response** = `0x7F <SID> <NRC>` where NRC `0x35` = invalid key, `0x36` = attempts exceeded (then the ECU locks for a delay or until reset).

**The unlock levels:** there are usually *multiple* security levels (one for reading DID, a higher one for flashing). Flashing requires the highest level.

---

## 4. How to defeat the seed/key gate (ranked)

1. **Extract the algorithm from firmware** — dump the ECU flash ([[05-Tools/Workflows/Firmware Extraction]]), locate the `0x27` handler, reverse `f(seed, key)` in Ghidra. This is the *clean* defeat. The algorithm is often a simple XOR/rotate/AES over the seed with a fixed key — easy once you have the code.
2. **Leaked key tables** — some ECUs use a fixed seed→key lookup table; a dealer tool or forum leak gives you the table.
3. **Brute/rainbow the seed space** — if the seed is only 16-bit and the key is a simple function, precompute.
4. **Fault injection** — glitch the ECU's "compare key" branch to skip the check (see the Brose RDP-defeat notes for the technique).
5. **Vendor diagnostic tool passthrough** — if you have (or emulate) the dealer tool, you get a legitimate key. The tool holds the algorithm; extracting *it* is often easier than the ECU.

**The strategic insight:** on Bosch/Brose, the seed/key is the *same class* of problem as the battery HMAC ([[06-Docs/Standards/BMS Handshake Elimination]] §7) — keyed crypto you can't reverse from I/O pairs. The attack is always **extract the algorithm/key from flash**.

---

## 5. The flashing session flow (complete)

```
Tester                                    ECU
  │── 0x10 03 (extended session) ────────►│
  │── 0x3E 00 (tester present, keepalive)►│   (repeat periodically)
  │── 0x27 01 (seed request) ───────────►│
  │◄─ 0x67 01 <seed> ────────────────────│
  │── 0x27 02 <key> ────────────────────►│
  │◄─ 0x67 02 (unlocked) ────────────────│
  │── 0x10 02 (programming session) ────►│
  │── 0x2E <DID> <erase params> ────────►│   (erase flash sectors)
  │── 0x34 00 <addr> <size> ────────────►│   (request download)
  │◄─ 0x74 <max block size> ─────────────│   (ECU grants, gives block size)
  │── 0x36 <block> ─────────────────────►│   (transfer data, one block at a time)
  │   ... repeat 0x36 for each block ... │
  │── 0x37 ─────────────────────────────►│   (exit transfer)
  │── 0x11 01 (ECU reset) ──────────────►│   (boot into new firmware)
```

**Gotchas:** (1) send `0x3E TesterPresent` or the ECU drops the programming session mid-flash (bricks risk). (2) The block size from `0x74` is a hard limit — exceed it and the transfer fails. (3) Some ECUs require a **second** security level before `0x34`.

---

## 6. Reading parameters (0x22) and DTCs (0x19)

- **ReadDataByIdentifier (0x22):** `0x22 <DID hi> <DID lo>` → `0x62 <DID> <data>`. DIDs are vendor-defined; the dealer tool's DID list is your map. Common DIDs: VIN/serial, software version, battery SoC, motor temp, total distance.
- **ReadDTCInformation (0x19):** sub-functions `0x02` (read by status), `0x0A` (read all supported). Bosch's "fault 591" (and the full code table) lives here — see [[02-Analysis/Notes/Bosch]].

---

## 7. UDS vs the e-bike reality

- **Bosch DiagnosticTool** → UDS over CAN to the drive unit (proprietary extended IDs + seed/key).
- **Brose service tool** → UDS over CAN.
- **FIT (Panasonic/Biketec)** uses CANopen SDO for its flashing (CiA 302), *not* UDS — see [[02-Analysis/Notes/Panasonic]] §3. Different gate, same idea (proprietary bootloader + auth).
- **Bafang/TSDZ2/VESC** don't use UDS at all — they flash over plain UART/USB/ST-Link. UDS is specifically a **Bosch/Brose-tier** concern.

**The practical upshot:** UDS is only relevant to the hardened, dealer-locked systems. For everything else, the flashing path is documented and open (BESST, OSF, VESC Tool, ST-Link).

---

## Related Notes

- [[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]] — the ISO-TP transport
- [[06-Docs/Standards/ISO 11898]] — CAN physical layer
- [[06-Docs/Standards/BMS Handshake Elimination]] — key-extraction playbook (§7)
- [[02-Analysis/Notes/Bosch]] — Bosch DiagnosticTool specifics
- [[02-Analysis/Notes/Brose]] — Brose service tool + RDP defeat

## Tags

#standard #uds #diagnostic #seed-key #security-access #flashing #iso #can #ebike-firmware
