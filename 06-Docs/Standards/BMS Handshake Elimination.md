---
title: "BMS / Charger Handshake Elimination — Master Playbook"
status: reference
tags: [methodology, bms, handshake, bypass, third-party-battery, charger, spoof, emulator, can, smbus, uart, hmac, aes, drm]
date_created: "2026-11-28"
related:
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Shimano]]"
  - "[[02-Analysis/Notes/Panasonic]]"
  - "[[06-Docs/Standards/Smart Battery System (SBS)]]"
  - "[[06-Docs/Standards/SMBus 2.0-3.0]]"
---

# BMS / Charger Handshake Elimination — Master Playbook

> **The goal, stated precisely.** Make any e-bike accept **third-party batteries** and **third-party chargers** by eliminating, spoofing, or sidestepping the smart-charger ↔ BMS ↔ drive-unit handshake. This is the single most-requested capability in e-bike hacking, and it is *not* one technique — it is a **decision tree** that forks on (a) which bus the handshake rides on, and (b) whether the auth is *static* (replayable), *rolling* (keyed MAC/CR), or *absent* (voltage-only).
>
> **The single most important strategic fact:** the **charger↔BMS gate** is almost always breakable (a dumb CC/CV charger + a bypass, or a 5 V sense-pin trick), while the **BMS↔drive-unit auth** is the hard part — Bosch/Shimano/Brose/Panasonic use keyed challenge-response that has *no* passive bypass. Always attack the charger leg first; it's the low-hanging fruit.

---

## 1. Why the handshake exists (and what you're actually defeating)

Four distinct functions get lumped under "the handshake." They're defeated differently, so split them:

| Function | What it does | Bus | Who does it | Defeat |
|---|---|---|---|---|
| **Cell safety gate** | charger needs real cell V/T before energizing the rail | SMBus/I²C, UART, CAN | charger ↔ BMS | spoof telemetry |
| **DRM / vendor lock-in** | only OEM battery+charger pairs authenticate | CAN, UART, eTube | charger ↔ BMS ↔ drive unit | spoof or extract key |
| **Anti-counterfeit** | cloned battery won't auth to drive unit | CAN/UART challenge-response | drive unit ↔ BMS | emulator or key |
| **Charge FET control** | BMS closes the charge MOSFET only after valid handshake | gate drive | BMS internal | bypass the FET |

The **cell safety gate** is legitimate engineering. The **DRM + anti-counterfeit** layers are what you're fighting when "third-party battery" is the goal. The **charge FET** is the physical choke point — everything above it is software trying to keep it closed.

---

## 2. The universal topology (what's on the wire, everywhere)

```
        SMART CHARGER                BMS (inside battery)                DRIVE UNIT (motor)
             │                              │                                 │
             │  ── poll: V/T/SOC ──────────►│                                 │
             │  ◄─ reply + auth ────────────│                                 │
             │  ── (valid) ────────────────►│  ── close charge FET ──►        │
             │  ====== MAIN DC RAIL (36/48/52 V) ======                       │
             │                              │  ◄── CAN/UART auth to motor ───►│
             │                              │                                 │
        Two SEPARATE gates:               [A] charge gate (charger↔BMS)  [B] discharge gate (BMS↔motor)
```

**Gate A** (charger↔BMS) and **Gate B** (BMS↔motor) are *different protocols on different buses*. Don't conflate them. The charger leg (A) is the one you defeat for "third-party charger"; the motor leg (B) is the one you defeat for "third-party battery."

---

## 3. The four strategies, in order of preference

### Strategy 1 — Do nothing (voltage-only systems)

Many controllers read **only pack voltage** and need zero handshake. If the drive unit's battery connector has just `B+` and `B-` (no data pin), you're done — wire any pack of the right voltage. This covers **TSDZ2, KT/Generic, VESC, and most aftermarket controllers**.

**How to confirm:** probe the battery connector. 2 pins = voltage-only. 3+ pins (with a thin data line) = there's a handshake.

### Strategy 2 — Spoof the handshake (least invasive)

Emulate the missing side with a microcontroller so the *other* side believes a genuine device is present. This is the right move when you can't (or don't want to) modify the pack.

- **BMS emulation** (to use a third-party charger): an Arduino/STM32 sits on the SMBus/UART/CAN lines, answers the charger's polls with valid voltage/temp/SOC/auth replies, and asserts charge-enable.
- **Charger emulation** (to charge an OEM pack from a dumb supply): emulate the genuine charger's handshake so the OEM BMS closes its charge FET.
- **Battery emulation** (to run a third-party pack on an OEM drive unit): the hardest form — must answer the *drive unit's* auth (see §7 for the keyed cases).

### Strategy 3 — Bypass the BMS comms (hardware)

Drive the pack's charge/discharge MOSFETs directly, ignoring smart comms. Locate the charge FET (a pair of MOSFETs between `C−` and `B−` on the BMS PCB), then either lift the gate drive and tie it high, or short `C−`/`B−` (loses protection — add your own fuse/BMS). This is the "keep the cells, throw away the brain" move.

### Strategy 4 — Replace the BMS (cleanest for DIY)

Rip out the smart BMS, install a **generic balancing BMS** (Daly, JBD/Overkill Solar, ANT) matched to series count + current. Then defeat the drive-unit's battery-auth separately (spoof the "battery present" frame, or confirm it's voltage-only). Generic BMSs output plain voltage and have no auth — this is the standard path for home-built packs.

---

## 4. The decision tree (start here)

```
                          ┌─ is there a DATA line on the battery connector? ─┐
                          │        NO (2-pin, voltage only)                  │        YES (3+ pin)
                          ▼                                                  ▼
                    Strategy 1: wire it                              ┌─ which bus? ─────────────┐
                    (TSDZ2/KT/VESC)                                  │ SMBus/I²C │ CAN │ UART   │
                                                                     └───────────┴─────┴────────┘
                                                                              │
                                                          ┌───────────────────┴───────────────────┐
                                                     Is the auth STATIC (replayable) or ROLLING (keyed)?
                                                          │                                   │
                                                      STATIC                            ROLLING (HMAC/AES/CR)
                                                          │                                   │
                                                  replay/spoof with a              dump the BMS MCU (SWD/glitch)
                                                  $2 MCU (easy)                    → extract key → compute response
                                                                                               │
                                                                                     (Panasonic = 6502 dump, §7;
                                                                                      Bosch/Shimano = hardened MCU + RDP)
```

---

## 5. Generic procedure — spoof approach (for a replayable/static handshake)

1. **Capture the handshake.** Logic analyzer / CAN sniffer on the battery-comm lines while a *genuine* charger + battery pair is connected. Record every message across multiple power cycles.
2. **Identify challenge vs response.** Diff messages: a random-looking byte field (the challenge) vs a deterministic-looking field (the response). Note lengths — 16 bytes = AES block, 20 bytes = SHA-1/HMAC, 8 bytes = truncated MAC.
3. **Test if it's static or rolling.** Replay the *same* capture. If it works every time → static (trivial). If it changes per session → rolling (keyed) → go to §7.
4. **Emulate.** Arduino/STM32 replays the captured response (static) or computes it (rolling, after key recovery).
5. **Verify.** Confirm the charger closes the rail / drive unit accepts the battery.

**Captured-frame example (Bafang-style UART, from the Bafang note):**

```
# Bafang battery UART framing — 0x11 / 0x16 delimiters, checksummed
11 <len> <cmd> <payload...> <chk> 16
```

See [[02-Analysis/Notes/Bafang]] for the full byte map; Bafang is *unencrypted*, so its "handshake" is just a data poll you can answer with the published register map.

---

## 6. Generic procedure — BMS-replace approach (DIY pack)

1. **Open the pack.** Note cell count (`10S=36 V`, `13S=48 V`, `14S=52 V`) and chemistry (Li-ion NMC vs LiFePO4 — different charge voltages).
2. **Remove the smart BMS**, keep the balance leads.
3. **Install a generic BMS** (Daly/JBD/ANT) with matching series count and current rating.
4. **Defeat drive-unit auth** — spoof the "battery present" CAN/UART frame, or confirm voltage-only.
5. **Charger** — dumb CC/CV charger matched to pack voltage; no handshake.

**Generic BMS wiring (10S example):**

```
Pack + ──► BMS P+ ──► discharge connector (+)
         B0..B10 (balance leads, one per cell junction)
Pack − ──► BMS B− ──► BMS P− ──► discharge connector (−)
                  └── charge − ──► charger (−)   (charge through same FETs or a separate C− port)
```

The **separate C− port** (charge-through) vs **common port** distinction matters: a common-port BMS shares the FET bank for charge+discharge; a split-port has a dedicated charge FET (easier to bypass just the charge leg).

---

## 7. The keyed (rolling) cases — extract the key, then compute

When the auth is HMAC/AES/challenge-response (Panasonic classic, Bosch, Shimano, Brose), replay fails and you must **recover the key**. This is the hard tier. The attack is always the same shape:

### 7.1 Identify the crypto

- **160-bit (20-byte) response** → SHA-1 or HMAC-SHA1 (Panasonic classic, §7.2).
- **128-bit (16-byte) response** → AES (ECB/CBC) or truncated HMAC.
- **Rolling 8-byte code** → truncated MAC or a counter-based scheme (Brose/Bosch diagnostic seed-key).

Look for the constants: SHA-1 = `0x5A827999 0x6ED9EBA1 0x8F1BBCDC 0xCA62C1D6`; AES S-box = the 256-byte table starting `63 7C 77 7B F2 6B 6F C5...`.

### 7.2 Case study — Panasonic 36 V (the reference attack)

From the RE StackExchange Q24833 (`https://reverseengineering.stackexchange.com/questions/24833/...`), the Panasonic classic battery (also Victoria/Kalkhoff/Raleigh/Flyer/Kettler) uses:

```
Frame:  FF FF <len> <cmd> <payload> <checksum=(0x100-sum)&0xFF>
Auth:   B2 = challenge (20-byte nonce)  →  D2 = response (20-byte HMAC-SHA1 digest)
MCU:    Renesas M37512 (8-bit 6502-core)
```

- Avalanche (single-bit challenge change → totally different response) + entropy 1.0 → confirmed keyed hash.
- **The key sits in the M37512 flash.** The 6502 has no RDP, so dump flash with a TL866/MiniPro universal programmer → recover the key → run HMAC-SHA1 on an Arduino/STM32 to emulate the battery or charger.
- **This is the archetype:** crypto is strong, but the *storage* (unhardened flash) is weak. Contrast with Bosch/Shimano where the same-class key lives behind RDP on a hardened MCU → must glitch or side-channel.

See [[02-Analysis/Notes/Panasonic]] for the full packet captures and the 200k-pair CSV.

### 7.3 Key-extraction toolchain

1. **Dump flash** — SWD via [[05-Tools/Gadgets/ST-Link]] + OpenOCD (STM32), or a universal programmer (6502/8-bit parts), or UART ROM bootloader ([[05-Tools/Scripts/stm32-flasher]]).
2. **If RDP-protected** — voltage-glitch / fault injection, or read via a vulnerable peripheral (see the Brose note's RDP-defeat notes).
3. **Locate the key** — search the dump for high-entropy 16/20-byte regions near the crypto constants.
4. **Reimplement** — HMAC-SHA1/AES on the emulator, wire to the bus, answer challenges.

---

## 8. The charger-leg bypass (defeating "smart charger required")

This is the *easiest* win, and applies even when the drive-unit auth is unbroken. Two independent techniques:

### 8.1 Dumb CC/CV charger + BMS-replace

If you've already replaced the BMS with a generic one (§6), the "smart charger" requirement vanishes — any CC/CV supply at the right voltage charges the pack. The generic BMS handles termination.

### 8.2 The 5 V charge-port sense-pin trick (Bosch-style)

Some OEM chargers/batteries use a **sense pin** to detect a genuine charger. Pulling or tying that pin (often a 5 V enable) makes the BMS accept a dumb supply. This is the **Bosch charge-port bypass** — see [[02-Analysis/Notes/Bosch]] for the exact pin. The *general* lesson: **look for an enable/sense line separate from the data bus** — that's a physical bypass that sidesteps crypto entirely.

### 8.3 Charger emulation (when the battery is OEM and must stay OEM)

If you must charge an *unmodified* OEM battery (can't open it, want to keep auth), emulate the **genuine charger's** handshake so the OEM BMS closes its charge FET. Capture the charger↔battery exchange (§5 step 1), replay/respond, drive the DC rail from a bench supply. This is the "don't touch the battery" version of Strategy 2.

---

## 9. Decision matrix by brand (full)

| Brand | Battery handshake | Bus | Auth type | Easiest third-party path | Difficulty |
|---|---|---|---|---|---|
| **TSDZ2** | none | — (voltage) | none | wire any pack | ★ |
| **KT / generic** | none | — | none | wire any pack | ★ |
| **VESC** | none (configurable CAN) | — | none | wire any pack | ★ |
| **Bafang** | data poll (no crypto) | UART 0x11/0x16 / CAN | plaintext | spoof battery data / emulator (GitHub exists) | ★★ |
| **VOTOL / ASI / Kelly** | optional CAN BMS | CAN | config-gated | disable CAN BMS in config → voltage-only | ★★ |
| **Yamaha (legacy 3-pin)** | byte-mapped, no crypto | UART 2400 8E1 | plaintext | open emulator (gamerpaddy/avdweb) | ★★ |
| **Yamaha (Giant SyncDrive CAN)** | CAN | CAN | light | emulator (no public key needed) | ★★★ |
| **Panasonic (classic)** | **HMAC-SHA1 challenge-response** | UART | **keyed** | dump M37512 → key → emulate | ★★★★ |
| **Panasonic (FIT)** | CANopen + auth objects | CANopen 500k | keyed-ish | map auth objects → CAN emulator | ★★★★ |
| **Bosch** | proprietary CAN + auth | CAN (FD on Smart) | keyed | BMS-replace + emu battery CAN ID, or charge-port pin bypass | ★★★★ |
| **Shimano** | eTube + auth | UART/BPSK/CAN | keyed (0x30 handshake, CRC-16/X-25) | BMS-replace + emulate battery frame | ★★★★ |
| **Brose** | proprietary CAN + auth | CAN 250k ext | keyed | BMS-replace + emulate battery CAN ID | ★★★★ |

---

## 10. The emulator hardware reference

A universal "battery/charger emulator" board covers most spoof jobs. Reference parts:

| Role | Part | Notes |
|---|---|---|
| MCU | STM32F103 "Blue Pill" / Arduino Nano / ESP32-C3 | STM32 for CAN (bxCAN), ESP32 for BLE→CAN gateways |
| CAN transceiver | **SN65HVD230** / MCP2515 | the e-bike standard; 3.3 V, 250 k–1 M |
| UART level shift | open-drain + 4.7 kΩ pull-up (matches Yamaha/Panasonic single-wire) | see [[02-Analysis/Notes/Yamaha]] |
| SMBus/I²C | direct (3.3 V) | matches laptop-style smart batteries (SBS, §11) |
| Logic capture | [[05-Tools/Gadgets/logic-analyzer]] (sigrok/PulseView) | capture *before* you emulate, always |
| Programmer | [[05-Tools/Gadgets/ST-Link]] / TL866 | for key extraction (§7) |

**Working template:** the Bafang CAN Battery Emulator (`https://github.com/kezcelm/Bafang-CAN-Battery-Emulator`) is an ESP32-C3 + SN65HVD230 that reads a JBD BMS over BLE and *emits Bafang CAN battery frames* — a drop-in reference for how to structure *any* battery emulator. Swap the transport (UART/HMAC for Panasonic, CANopen for FIT) and reuse the architecture.

---

## 11. Standard battery protocols (the easy, documented handshakes)

Not every "smart" battery is DRM'd. Two open standards cover many systems — know them so you don't over-engineer a key extraction when the battery speaks an open protocol:

- **Smart Battery System (SBS)** — SMBus/I²C register map (SoC, V, I, T, cycle count, manufacturer). Laptop-style batteries and many LEV packs. Read/write the registers and you've got the handshake for free. See [[06-Docs/Standards/Smart Battery System (SBS)]].
- **SMBus 2.0/3.0** — the transport + PEC-8 CRC. See [[06-Docs/Standards/SMBus 2.0-3.0]].

TI's **SLUA782** app note (`https://ti.com/lit/pdf/slua782`) documents the exact **UART-over-CAN-physical-layer** scheme Panasonic-style LEV batteries use (TI bq78350 host, MSP430 UART engine, ISO1050 transceiver) — required reading for the classic-Panasonic-class systems.

---

## 12. Safety & scope notes

- **Bypassing the charge FET / shorting C−/B− removes cell-level protection.** Always add a fuse and a generic BMS *somewhere* in the path — do not run a bare pack.
- **Li-ion vs LiFePO4 are not interchangeable charge voltages** (4.2 V/cell vs 3.65 V/cell). Match the charger to the chemistry or you will overcharge.
- **Derestriction and third-party-battery mods may void warranty and/or be illegal on public roads** in your jurisdiction. This playbook documents the *technique*; it does not endorse on-road use.

---

## 13. Per-brand deep-dive pointers

- [[02-Analysis/Notes/Bafang]] — plaintext UART/CAN battery comms (easiest real-world target)
- [[02-Analysis/Notes/Bosch]] — CAN/FD + auth, 5 V charge-port pin bypass
- [[02-Analysis/Notes/Shimano]] — eTube + 0x30 handshake + CRC-16/X-25
- [[02-Analysis/Notes/Brose]] — 250k extended CAN + auth, MC9S12 RDP defeat
- [[02-Analysis/Notes/Panasonic]] — HMAC-SHA1 challenge-response, M37512 key extraction
- [[02-Analysis/Notes/Yamaha]] — byte-mapped 3-pin, working open emulator
- [[02-Analysis/Notes/TSDZ2]] — voltage-only, trivial

## Tools

- [[05-Tools/Scripts/bms-smbus-decoder]]
- [[05-Tools/Scripts/can-sniffer]]
- [[05-Tools/Gadgets/bus-pirate]]
- [[05-Tools/Gadgets/logic-analyzer]]
- [[05-Tools/Gadgets/ST-Link]]
- [[05-Tools/Gadgets/usb-can-adapter]]

## Tags

#bms #handshake #bypass #third-party-battery #charger #spoof #emulator #hmac #drm
