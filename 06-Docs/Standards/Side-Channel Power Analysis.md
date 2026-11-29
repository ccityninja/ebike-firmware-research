---
title: "Side-Channel Power Analysis (SPA / DPA)"
status: reference
tags: [attack, side-channel, power-analysis, spa, dpa, key-extraction]
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/Fault Injection & Voltage Glitching]]"
  - "[[06-Docs/Standards/BMS Handshake Elimination]]"
  - "[[02-Analysis/Notes/Panasonic]]"
---

# Side-Channel Power Analysis (SPA / DPA)

**Scope:** Recovering cryptographic keys from an e-bike MCU by *watching its power consumption* while it computes — no physical key extraction, no glitch, no lockout to bypass.

> **Why this matters.** The Panasonic BMS challenge/response ([[02-Analysis/Notes/Panasonic]] §7) is HMAC-SHA1 with the key in flash. If the flash is dumpable, you read the key directly. But when the chip *is* locked — Bosch/Brose/BMS — you can't read the key. **Power analysis recovers the key anyway**, by observing the current the CPU draws while doing the crypto. It's the attack that works when *both* extraction *and* glitching fail.

---

## 1. The idea — crypto leaks through the power line

A CPU drawing power to compute an AES/HMAC operation draws a *data-dependent* amount of current: a key bit of `1` vs `0` drives different transistors, different in the S-box lookup, a measurably different current spike. A **differential power analysis (DPA)** collects thousands of these traces, statistically correlates them against key hypotheses, and **recovers the key byte-by-byte**.

- **SPA (simple)** — look at a *single* trace and read the secret directly (e.g. a visible branch or a blindingly obvious loop count). Works on naive implementations.
- **DPA (differential)** — statistically separate the key-dependent signal from noise across many traces. Works against *correct* crypto (AES/HMAC are not weak — the *implementation's power signature* is).

**The key insight for e-bikes:** the crypto is almost always a **software AES/HMAC on a bare-metal MCU** — no masking, no constant-time countermeasures, no hardware crypto. That's the *ideal* DPA target.

---

## 2. The setup

```
Target MCU (BMS / DRV)  ──VDD──┬── current shunt (or EMFI coil for EM side-channel)
                               │
                          ┌────┴─────┐
                          │ ChipWhisperer │  (captures power trace, syncs to trigger)
                          └────┬─────┘
                               │ USB
                          PC (run DPA attack in Python)
```

**Capture loop:**

1. Send the **known challenge** to the BMS (you control the input — a chosen plaintext).
2. The BMS computes the response (HMAC/AES) — **capture the power trace during that window**.
3. Repeat thousands of times with *different* challenges, aligning each trace to a trigger (the comms start byte, a GPIO toggle, or a reset).
4. **DPA:** for each candidate key byte, correlate the predicted intermediate (from the known plaintext + candidate key) against the measured power. The correct key byte gives a visible correlation spike.

The ChipWhisperer ecosystem does all of this in Python (`chipwhisperer` library) with `scared`/`lascar` for the attack math.

---

## 3. The e-bike payoff

| Target | Crypto | Side-channel result |
|---|---|---|
| **Panasonic BMS** (HMAC-SHA1 key) | key in flash | *if flash is locked*, recover the HMAC key via DPA → build emulator |
| **Bosch/Brose** (AES firmware encryption) | AES-128 key | recover the AES key → decrypt firmware without RDP unlock |
| **BMS SMBus auth** (CRC/HMAC) | challenge/response | recover the response key → spoof a third-party charger |

**This is the answer to "how do I get the key when the chip won't give it up."** Extraction = read the key if flash is open. Glitching = force the lock off. Power analysis = **recover the key through the side-channel, no lock bypass needed at all.**

---

## 4. Tools

| Tool | Role | Link |
|---|---|---|
| **ChipWhisperer** (Husky/Lite) | power trace capture + sync | newae.com |
| **scared / lascar** | DPA/CPA attack libraries (Python) | github.com (eshard/lascar, ANSSI-FR/scared) |
| **PicoScope / high-rate scope** | raw trace capture alternative | picotech.com |
| **EM probe + LNA** | EM side-channel (no VDD access, potted target) | various |

---

## 5. Honest boundaries

- **You need access to the power line (or an EM probe on the chip)** — a potted BMS means EM, which is harder and needs a good probe + LNA.
- **Software crypto only** — if the target uses a **hardware AES/TEE** (rare in e-bikes, more common in phones), DPA is far harder.
- **It's a statistical attack** — thousands of traces, and you need the *same key* across them (true for a fixed BMS key).
- **Time + equipment** — this is the most *involved* attack in the vault, but it's also the only one that defeats a locked, non-glitchable, correct-crypto target.

**When to reach for it:** locked flash (no extraction) *and* failed/undesirable glitching *and* the crypto is software AES/HMAC — i.e. the high-end Bosch/Brose/BMS targets. For everything else, extraction or glitching is faster.

---

## Related

- [[06-Docs/Standards/Fault Injection & Voltage Glitching]] — the passive/active sibling
- [[06-Docs/Standards/BMS Handshake Elimination]] — the keyed protocol you're recovering the key *for*
- [[02-Analysis/Notes/Panasonic]] — the concrete HMAC-SHA1 case
- [[05-Tools/Workflows/BMS Protocol Reverse Engineering]] — capture the challenge/response to feed DPA

## Tags

#attack #side-channel #power-analysis #spa #dpa #key-extraction #ebike-firmware
