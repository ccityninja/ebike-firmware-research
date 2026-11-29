---
title: "Dealer Tool & Dongle Emulation"
status: reference
tags: [attack, dealer-tool, dongle, emulation, bosch, brose, auth]
date_created: "2026-11-28"
related:
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Brose]]"
  - "[[06-Docs/Standards/UDS (ISO 14229)]]"
  - "[[06-Docs/Standards/BMS Handshake Elimination]]"
---

# Dealer Tool & Dongle Emulation

**Scope:** Emulating the manufacturer's dealer/service tool to unlock, flash, and diagnose the closed brands (Bosch/Brose/Shimano) that have no public firmware path.

> **Why this matters.** Bosch/Brose/Shimano don't expose open firmware and *do* encrypt + sign everything. But every one of them is serviceable — a **dealer tool + a dongle** talks to the drive unit over CAN/UART, authenticates, and flashes. **Emulating that dongle is the legitimate unlock** for the closed brands: you don't crack the crypto, you *become the dealer*.

---

## 1. The dealer ecosystem

| Brand | Dealer entry | Dongle / interface | Channel |
|---|---|---|---|
| **Bosch** | DiagnosticTool / dealer portal | **BEP** (Bosch Engineering/dealer interface), or the Trek DST dongle | CAN (ISO-TP) |
| **Brose** | Brose diagnostic tool | Brose dealer interface | CAN (ISO-TP) |
| **Shimano** | E-Tube / dealer tool | **SM-PCE1/PC-E2** USB interface | CAN/UART |

The pattern is identical across all three: a **dongle with a secret/key** authenticates to the drive unit, then the dealer tool speaks **UDS (ISO 14229)** to read/clear faults, change parameters, and **flash firmware** ([[06-Docs/Standards/UDS (ISO 14229)]]).

---

## 2. Why "emulate the dongle" instead of "crack the firmware"

- The firmware is **encrypted + signed** — cracking it is a fault-injection + side-channel effort ([[06-Docs/Standards/Fault Injection & Voltage Glitching]]).
- The dongle **already does the auth** — its key/secret is the *dealer's*, and it's sitting in a cheap USB/CAN dongle, not in the potted drive unit.
- **Emulating the dongle = the drive unit unlocks itself** — no crypto to break, because the dongle's auth *is* the key.

**The asymmetry:** the drive unit is hardened (potted, RDP, signed); the *dealer dongle* is a commodity USB device. Attack the weaker box.

---

## 3. The approach

### Step 1 — Acquire the dongle
- **Bosch:** the **Trek DST** is the known entry — Trek's dealer dongle for Bosch systems, historically obtainable via Trek dealers.
- **Shimano:** **SM-PCE1 / PC-E2** USB interfaces are sold openly (they're the *service* tool).
- **Brose:** the dealer interface, less commonly available — often the tightest.

### Step 2 — Observe the auth handshake
- Tap the CAN/UART between dongle and drive unit ([[05-Tools/Workflows/BMS Protocol Reverse Engineering]] — same method).
- Capture the **challenge/response** (UDS `0x27 SecurityAccess` seed/key) and any **session establishment**.

### Step 3 — Emulate
- **Replay** — if the auth is a static response, replay the captured key.
- **Extract the dongle's secret** — the dongle is a commodity MCU; dump it ([[05-Tools/Workflows/Firmware Extraction]]) and recover the key it uses to sign the `0x27` response.
- **Build a pass-through** — an **ESP32/CANable + Python** that speaks the dealer protocol: authenticate as the dongle, then issue UDS flash/parameter commands.

```bash
# Skeleton of the pass-through: a CANable speaking ISO-TP to the drive unit
# 1. bring up the CAN interface
sudo slcand -o -s8 -t sw -S 500000 /dev/ttyACM0 can0 && sudo ip link set up can0

# 2. speak UDS over ISO-TP (python-can-isotp)
#    SecurityAccess: send seed request, compute key with the extracted secret, send key
```

### Step 4 — Flash/configure
- With the session unlocked, use **UDS `0x34/0x36`** (request-download/transfer) to flash your firmware, or `0x2E` (write-data-by-id) to change parameters (speed limit, region, assist).

---

## 4. What this actually unlocks (per brand)

| Brand | What dealer auth gets you |
|---|---|
| **Bosch** | clear faults, region unlock (US/EU speed), firmware flash, **the Trek DST path** is the documented community unlock |
| **Brose** | parameter write (speed, assist curves), flash |
| **Shimano** | E-Tube parameter changes (gear ratios, assist), firmware update, **SM-PCE1 is the open tool** |

**The honest boundary:** "dealer auth" is not a single public tool — it's a *class* of attack (emulate the service dongle). Bosch's is the best-documented (Trek DST); Brose's is the hardest; Shimano's is the most open (SM-PCE1 is legitimately purchasable). This is the *highest-leverage real-world* unlock for the closed brands, and it sidesteps the crypto entirely.

---

## 5. Related

- [[02-Analysis/Notes/Bosch]] / [[02-Analysis/Notes/Brose]] / [[02-Analysis/Notes/Shimano]] — the closed targets
- [[06-Docs/Standards/UDS (ISO 14229)]] — the protocol the dealer tool speaks
- [[06-Docs/Standards/BMS Handshake Elimination]] — the same "emulate the trusted party" logic, battery side
- [[05-Tools/Workflows/BMS Protocol Reverse Engineering]] — capturing the auth to emulate

## Tags

#attack #dealer-tool #dongle #emulation #bosch #brose #shimano #uds #ebike-firmware
