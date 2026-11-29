---
title: eBike Controller Firmware — Index & Cross-Platform Comparison
status: draft
type: MOC
tags: [ebike, firmware, index, moc]
evidence: hypothesis
---

# Index

| Note | Vendor | MCU | Bus | Firmware status | Derestriction difficulty |
|---|---|---|---|---|---|
| [[02-Analysis/Notes/TSDZ2]] | Tongsheng | STM8S105 | UART 9600 | **Open source (OSF, frozen)** | Trivial (byte / OSF) |
| [[02-Analysis/Notes/KT_Generic]] | Kunteng / S06S / S12S | STM8S105 / S207 | UART 9600 | **Open source (OSEC)** | Easy (P/C params, frame spoof) |
| [[02-Analysis/Notes/VESC_Based]] | Vedder / Trampa / clones | STM32F405 | USB / UART / CAN 500k | **Open source (GPL-3.0) + tool** | None exists (config field) |
| [[02-Analysis/Notes/Phaserunner]] | Grin (ASI lineage) | ASI proprietary | CAN + serial | Closed; Suite config | Medium (two layers: CA3 + controller) |
| [[02-Analysis/Notes/ASI_Accel]] | Accelerated Systems | ASI proprietary | CANopen + RS-232 | Closed; BACDoor config | Medium (CANopen SDO can bypass lock) |
| [[02-Analysis/Notes/Kelly]] | Kelly Controls | proprietary 32-bit | RS-232 + J1939 CAN | Closed; config only | Easy (3 params), hardware-bound |
| [[02-Analysis/Notes/VOTOL]] | SIAECOSYS | STM32-class | TTL serial 9600/115200 + CAN | Closed; PC software | Easy (flux weakening = real ceiling move) |
| [[02-Analysis/Notes/Ananda]] | Ananda Drive | STM32F103 (inferred) | CAN (J1939-framed) | **None — no OSS, no flash path** | Hypothesis only |

# The one comparison that matters

```
  FOSS firmware ────────────────────────────── Closed, but configurable
  TSDZ2 (OSF)   KT (OSEC)   VESC           ASI   Phaserunner   Kelly   VOTOL   Ananda
      │            │          │              │        │           │       │        │
   flashable    flashable   flashable     serial    serial     serial  serial   nothing
   + source     + source    + source      config    config     config  config
                                              └──── CANopen ────┘
```

# Cross-cutting findings

**1. BMS/charger handshake elimination is genuinely trivial on 7 of 8 platforms.** TSDZ2, KT, Kelly, VOTOL and VESC run on pack voltage alone. ASI and Phaserunner have a CANopen BMS vocabulary but nothing requires it. Only OEM-customised ASI/Ananda builds may gate enable on a frame, and on those the fix is `candump` + `cansend` replay, not firmware work. **There is no cryptographic pack authentication anywhere in this set.** That is the headline result of the whole study.

**2. The display is the trust anchor on every UART platform.** TSDZ2 and KT both treat display→controller frames as authoritative for speed limits and assist levels. A $4 microcontroller on the bus owns the policy. This is the cheapest attack in the entire study and needs no firmware.

**3. "Open source" splits into two very different things.** VESC and OSF/OSEC give you the *control loop*. ASI/Kelly/VOTOL/Ananda give you a *parameter surface* with a closed loop underneath. Only the first lets you change the FOC maths; the second is sufficient for every derestriction and third-party-power goal, which is why the closed controllers are not actually limiting in practice.

**4. Physical limits bind before firmware limits on every platform here.** A derestricted TSDZ2 destroys its nylon gear; a derestricted S06S desolders FETs; a derestricted Kelly needs an 84 V rail for a "72 V" model. The firmware is the easy part.

**5. CAN is three different protocols under one name.** VESC = raw command packets. ASI/Phaserunner = CANopen (SDO/PDO). Kelly = J1939 broadcast. Ananda = J1939-framed IDs with a Bafang-derived map. Treating them as one thing is the most common analytical error.

**6. Ananda is the gap.** No firmware path, no published protocol, only inferred frame IDs from a display-translator repo and forum evidence. The note says so explicitly rather than filling the hole with plausible-sounding structure.

# Sibling notes in this vault

`Bafang.md`, `Bosch.md`, `Brose.md`, `Shimano.md` and `Yamaha.md` cover the OEM proprietary systems and are not part of this eight-platform comparison; consult them for the contrast between OEM cryptographic locking and the open/parameter-only platforms above.
