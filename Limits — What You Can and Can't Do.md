---
title: Limits — What You Can and Can't Do, Per Brand
type: reference
tags: [limits, capabilities, can-cant, per-brand, honest]
date_created: "2026-12-01"
---

# 🚧 Limits — What You Can & Can't Do, Per Brand

> **The honest, no-hype answer for every brand.** For each motor, this lists
> what's *actually* achievable, what's *blocked*, and why. Nothing here is a
> guess — every "can't" is backed by a fact in the linked brand note.
>
> **Legend:** ✅ = can do · ⚠️ = partial / with a catch · ❌ = can't (or no
> public route exists)

---

## The master table at a glance

| Brand | Flash custom firmware | Read/dump firmware | Derestrict | Third-party battery | Third-party charger |
|---|---|---|---|---|---|
| **VESC** | ✅ | ✅ | ✅ (setting) | ✅ | ✅ |
| **TSDZ2** | ✅ OSF | ✅ | ✅ | ✅ | ✅ |
| **KT / generic** | ✅ OSEC | ✅ | ✅ | ✅ | ✅ |
| **Bafang** | ✅ bbs-fw | ⚠️ (some RDP) | ✅ | ✅ | ✅ |
| **VOTOL / Kelly / ASI** | ❌ config only | ⚠️ | ✅ | ✅ | ✅ |
| **Phaserunner** | ❌ config only | ⚠️ | ✅ (two layers) | ✅ | ✅ |
| **Brose / Specialized** | ✅ (read+write) | ✅ | ✅ | ⚠️ BMS transplant | ✅ 5 V bypass |
| **Yamaha** | ⚠️ emulator | ⚠️ | ✅ | ⚠️ | ⚠️ |
| **Panasonic** | ❌ (read only) | ✅ | ⚠️ | ⚠️ HMAC | ⚠️ |
| **Shimano** | ❌ (drive unit) | ⚠️ | ⚠️ $150 cable | ✅ battery free | ⚠️ |
| **Bosch** | ❌ | ❌ | ⚠️ dealer only | ❌ | ✅ 5 V bypass |
| **Ananda** | ❌ | ❌ | ⚠️ spoof only | ⚠️ | ⚠️ |
| **Xiaomi / Ninebot** *(scooters)* | ✅ CFW | ✅ | ✅ | ⚠️ | — |

---

## The "easy" open platforms — almost nothing is off-limits

### VESC-based → [[02-Analysis/Notes/VESC_Based]]
- ✅ **Flash any firmware** — it's fully open source (GPL), build or download.
- ✅ **Change everything** — FOC maths, current limits, regen, everything.
- ✅ **No derestriction "hack" needed** — speed limit is just a config field.
- ❌ **Nothing is locked.** The only limits are physical (motor heat, battery).

### TSDZ2 → [[02-Analysis/Notes/TSDZ2]]
- ✅ **Flash OSF** (open-source firmware) — replace the whole stock firmware.
- ✅ **Derestrict** — a config byte, or just use OSF.
- ✅ **Third-party battery/charger** — runs on pack voltage alone, no handshake.
- ⚠️ **Original OSF is frozen** — the project moved to VESC+ESP32; use the
  actively-maintained forks (`emmebrusa`).
- ❌ **Can't** exceed the motor's real physical limits (nylon gear strips).

### KT / generic (Kunteng) → [[02-Analysis/Notes/KT_Generic]]
- ✅ **Flash OSEC** — open-source replacement firmware, with a GUI configurator.
- ✅ **Derestrict** — P/C parameter change, or frame spoof from the display.
- ✅ **Third-party battery/charger** — voltage-only, no auth.
- ❌ **Can't** change the FOC maths (OSEC is closed under the hood for the
  control loop — you get a *parameter surface*, not full source for the maths).

---

## The "config-only" controllers — tune, don't re-flash

### VOTOL / Kelly / ASI / Phaserunner → [[02-Analysis/Notes/VOTOL]] · [[02-Analysis/Notes/Kelly]] · [[02-Analysis/Notes/ASI_Accel]] · [[02-Analysis/Notes/Phaserunner]]
- ✅ **Derestrict** — change speed/current limits over serial with free software.
- ✅ **Third-party battery/charger** — no crypto handshake.
- ⚠️ **Readout protection** — production units usually have RDP enabled, so you
  can't dump the firmware without defeating it (earlier boards sometimes don't).
- ❌ **No custom firmware** — these are closed-source; there is no community
  port like OSF/OSEC. You can *tune parameters*, you can't *change the code*.
- ⚠️ **Phaserunner specifically** has a *two-layer* limit: the CA3 display **and**
  the controller both need the limit raised — change one and you're still capped.

---

## Bafang — easy, but with one gotcha → [[02-Analysis/Notes/Bafang]]

- ✅ **Flash bbs-fw / bbsxtra** — open-source replacement firmware (fixes the
  Error 30 fault on BBSHD too).
- ✅ **Derestrict** — programming cable + app, no soldering.
- ✅ **Third-party battery/charger** — plaintext CAN, no auth.
- ⚠️ **The gotcha:** newer **M-series** Bafang units have **RDP (read
  protection) Level 1** and **unmapped SWD pads** — so while BBS02/BBSHD flash
  fine over UART, the newer M-series can't be dumped or SWD-debugged.

---

## The "locked OEM" systems — where the limits actually bite

### Brose / Specialized → [[02-Analysis/Notes/Brose]]
- ✅ **Full firmware dump** — the *only* major platform where a drive-unit dump
  has been publicly demonstrated (MC9S12XEQ512, 16-bit automotive silicon).
- ✅ **Read AND write** the flash — MCU unlocked with VVDI-Prog / X-Prog /
  UPA-USB, or the free **USBDM** route.
- ✅ **Derestrict** — the maps are in MCU flash (WinOLS/TunerPro-readable).
- ✅ **Third-party charger** — the **5 V sense-pin bypass** is documented and
  commercially exploited.
- ⚠️ **Third-party battery** — still gated by a CAN challenge-response (unsolved),
  but BES2-class bikes accept **OEM-BMS transplants** (keep the board, new cells).
- ❌ **Can't** do it without a programmer — this one needs hardware, not just a cable.

### Shimano → [[02-Analysis/Notes/Shimano]]
- ⚠️ **Drive-unit write needs the SM-PCE02 dongle (~$150)** — it's hardware, not
  auth you can crack. No free drive-write exists yet.
- ✅ **Battery side is free** — the BT-E60xx firmware/tooling is open
  (CapnDeCode's 3D-printable connector + gregyedlik's BT-E60xx repo).
- ✅ **Third-party battery** — battery side is the free path.
- ❌ **Can't** freely re-flash the EP8/EP6 drive unit; parameter writes to EP8
  are **not available** with free tooling.

### Yamaha → [[02-Analysis/Notes/Yamaha]]
- ✅ **Emulator route works** — the dealer-handshake has been solved via emulation.
- ⚠️ **Derestrict** — achievable, but via the emulator path, not a simple flash.
- ⚠️ **Battery/charger** — partial; some auth, some workarounds. See the note.

### Panasonic → [[02-Analysis/Notes/Panasonic]]
- ✅ **Read the firmware** — the Renesas M37512 (8-bit, 6502-core) has **no
  read-out protection**; dump it with a cheap programmer.
- ⚠️ **Battery auth is HMAC-SHA1** — the key lives in that M37512 flash, so
  dumping it *is* the unlock (recover the key = own the battery ecosystem).
- ❌ **No replacement firmware** — you can read and understand it, but there's
  no community port to *load* something new.
- ❌ **Motor controller MCU not publicly identified** — no public teardown of the
  classic motor controller itself.

### Bosch → [[02-Analysis/Notes/Bosch]]
- ❌ **No firmware dump exists** — secure boot + dealer-signed updates; the
  security boundary is the MCU *and* the CAN auth.
- ❌ **Can't flash or modify the drive unit** — no public flash path, full stop.
- ❌ **Third-party battery** — blocked by the BMS challenge-response
  (`0x72/0x73 → 0x80/0x81`); **no published solver exists.** This is the single
  hardest gate in the whole vault.
- ✅ **Third-party charger** — the charger handshake *is* bypassable (5 V sense
  line, documented).
- ⚠️ **Derestrict** — the speed limit is gated behind **UDS seed-key access**;
  the working "unlock" at scale is the *official* region-profile change through
  the dealer tool, not a hack.

### Ananda → [[02-Analysis/Notes/Ananda]]
- ❌ **No firmware path** — no open-source firmware, no published flash method.
- ❌ **No published protocol** — only *inferred* CAN frame IDs from a
  display-translator repo + forum evidence.
- ⚠️ **Derestrict** — possible by *spoofing* the speed signal, but that's it.
- ❌ **Can't** dump or re-flash — nothing public exists. This is the vault's
  explicit "gap" brand; the note says so rather than inventing structure.

---

## The one rule that explains almost everything

**The security boundary tells you what's possible.**

- **Open platforms** (VESC, TSDZ2, KT) → boundary is *nothing*; you can do everything.
- **Config-only controllers** (VOTOL/Kelly/ASI/Phaserunner) → boundary is the
  *parameter surface*; you can tune, not re-code.
- **Brose** → boundary is a *programmer-bypassable* 16-bit MCU; read+write works.
- **Bosch** → boundary is *cryptographic* (CAN auth + secure boot); that's why
  the drive unit stays locked while the charger bypass still works.

If a brand is "hard," it's because its lock is crypto, not because the
community hasn't tried. That's the honest dividing line.

---

## Related

- [[Flashable Firmware Index]] — what firmware we can actually load today
- [[Plain English Guide]] — the non-technical entry point
- [[06-Docs/Vendor/Vendor Guides]] — "what brand is my bike" plain-language map
- [[Master Playbook#3. Dealer-level access — cost & feasibility matrix]] — the $0 vs paid routes

---

## Tags

#limits #can-cant #per-brand #honest #capabilities #blocked
