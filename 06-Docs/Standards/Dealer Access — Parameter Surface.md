---
title: "Dealer Access — Parameter Surface"
status: draft
evidence: hypothesis
tags: [dealer-access, parameters, speed-limit, current-limit, can, uds, capability-matrix]
date_created: "2026-11-29"
related:
  - "[[06-Docs/Standards/Dealer Access — Free Path]]"
  - "[[06-Docs/Standards/Dealer Tool & Dongle Emulation]]"
  - "[[06-Docs/Standards/UDS (ISO 14229)]]"
  - "[[06-Docs/Standards/Motor Control Theory]]"
  - "[[02-Analysis/Notes/VESC_Based]]"
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Brose]]"
  - "[[02-Analysis/Notes/Shimano]]"
---

# Dealer Access — Parameter Surface

**Scope:** once you *have* dealer access (bought, borrowed, or emulated — see
[[06-Docs/Standards/Dealer Tool & Dongle Emulation]]), **which settings can you
actually change, and which are out of reach at any level of access?** This note
catalogs the parameter surface per platform. It deliberately contains no
per-model tuning recipes: the interesting engineering question is *where the
number lives*, not what to set it to.

> **The one-line answer.** Dealer tools expose **presentation and eligibility**
> parameters — speed limit, region, wheel circumference, assist levels, odometer,
> fault memory. They essentially never expose **power-stage parameters** — battery
> current limit, phase current limit, FET junction limits, current-loop gains.
> Those are compiled into the motor controller's firmware. "More amps" is a
> *firmware/controller* question, not a dealer-session question, on every closed
> brand in this vault.

---

## 1. What a dealer session exposes (closed brands)

Legend: ✅ exposed as a writable parameter · ◐ exposed, but constrained (model/
region/version-gated) · ❌ not exposed by the dealer tool · ? unknown, unverified.

| Parameter class | Bosch | Brose | Shimano | Panasonic | Evidence |
|---|---|---|---|---|---|
| **Speed limit / region** | ◐ US·EU·JP variants; dealer-set on BES2, region-locked on BES3 | ◐ region variants exist; dealer-set on some models | ◐ firmware/region variant, not a user knob | ❌ | hypothesis |
| **Wheel circumference** | ✅ | ✅ | ◐ (sensor-based, limited) | n/a | hypothesis |
| **Assist levels / curves** | ◐ mode set fixed per model | ◐ model-dependent | ◐ E-Tube "assist character" on newer drives | ❌ | hypothesis |
| **Odometer / service interval** | ✅ reset/write | ✅ | ✅ | ❌ | hypothesis |
| **Fault memory (read/clear)** | ✅ UDS `0x19`/`0x14` | ✅ | ✅ | ❌ | cited |
| **Battery / BMS configuration** | ◐ pairing, capacity class | ◐ | ◐ | ❌ | hypothesis |
| **Firmware flash** | ◐ signed images only | ◐ | ◐ signed, E-Tube | ❌ | cited |
| **Battery current limit** | ❌ | ❌ | ❌ | ❌ | hypothesis |
| **Phase current limit** | ❌ | ❌ | ❌ | ❌ | hypothesis |
| **Current-loop / FOC gains** | ❌ | ❌ | ❌ | ❌ | hypothesis |

**Why the last three rows are all ❌:** the dealer tool speaks UDS over ISO-TP
([[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]]) and writes *parameter
identifiers* — the drive unit's application accepts a fixed, signed list of IDs.
The power stage is configured at build time from constants in the motor-control
firmware ([[06-Docs/Standards/Motor Control Theory]]). A parameter the application
doesn't implement cannot be written by a tool that speaks to the application, no
matter how privileged the session is. This is the structural reason "dealer
access" and "more amps" are different projects.

---

## 2. Where each value actually lives

| Value | Storage | Written by | Readable with |
|---|---|---|---|
| Speed limit / region | application config block (EEPROM/DFlash) | dealer tool param write | dealer session, or flash dump |
| Wheel circumference | same config block | dealer tool | dealer session, or flash dump |
| Assist curves | firmware tables (sometimes config) | build-time, occasionally dealer | flash dump + [[05-Tools/Workflows/Static Analysis]] |
| Odometer, service counter | EEPROM, checksummed | dealer tool | dump |
| Fault memory | RAM/NVM ring buffer | drive unit itself | UDS `0x19` |
| **Battery/phase current limit** | **firmware constant / calibration** | **nobody, post-build** | **flash dump only** |
| Current-loop gains | firmware constant | nobody | flash dump only |

The practical consequence: on a closed brand, changing a *speed limit* is a
parameter write; changing a *current limit* is a firmware patch, and on
signed-boot systems ([[06-Docs/Standards/Firmware Signing (TEA ECDSA)]],
[[06-Docs/Standards/OTA Updates & Anti-Rollback]]) a patched image will not boot.
That is the wall — not the dealer credential.

---

## 3. The open controllers: where current *is* a parameter

The honest answer to "how do I get more amps" is: **buy or build a controller
whose current limits are first-class configuration.** Every platform below
exposes battery and phase current limits to the owner, by design, with no dealer
concept at all.

| Platform | Config surface | Current limits exposed | Evidence |
|---|---|---|---|
| **VESC** ([[02-Analysis/Notes/VESC_Based]]) | VESC Tool over USB/CAN, open firmware | ✅ battery A, motor A, absolute max, per-side | cited |
| **KT / generic** ([[02-Analysis/Notes/KT_Generic]]) | LCD parameter menu (C/P settings) | ◐ current *class*, not amps | hypothesis |
| **Bafang** ([[02-Analysis/Notes/Bafang]]) | BESST / vendor PC tool | ◐ assist and speed; amps via firmware variant | hypothesis |
| **VOTOL** ([[02-Analysis/Notes/VOTOL]]) | vendor PC software over UART/CAN | ✅ battery/phase A | cited |
| **Kelly** ([[02-Analysis/Notes/Kelly]]) | vendor config software | ✅ battery/phase A | cited |
| **ASI / Accel** ([[02-Analysis/Notes/ASI_Accel]]) | vendor software | ✅ battery/phase A | cited |
| **Phaserunner** ([[02-Analysis/Notes/Phaserunner]]) | vendor software | ✅ battery/phase A | cited |

This is the same distinction as §1 read in reverse: the parameter exists because
the firmware *implements* it as a tunable, not because the tool is more powerful.

---

## 4. The ceiling you hit before the config does

Raising a current limit on a platform that allows it moves the constraint, it does
not remove one. In order of how often it bites:

1. **BMS over-current trip** — the pack's protection FET opens; the bike cuts out
   under load, usually at the worst moment. See
   [[06-Docs/Standards/BMS Handshake Elimination]] for how the BMS is talked to at all.
2. **Thermal** — motor winding insulation and FET junction temperature, not the
   number in the config, set the sustained limit. A 30 s burst and a 30 min climb
   are different problems.
3. **Mechanical** — chain, freewheel, hub splines, brake capacity. These are
   rated well below what the electronics can deliver once derestricted.
4. **Legal** — in NZ a power-assisted cycle is ≤300 W ([[Master Playbook]] §1);
   above that it is a motor vehicle, with licensing, helmet and insurance
   consequences. Most "more amps" experiments put a bike outside that definition
   the moment they are ridden on a road.

---

## 5. Verifying any row on your own hardware

Frontmatter marks this note `hypothesis` because the per-model specifics are
inferred from protocol structure and community reports. Treat every ✅/❌ as a
claim to test, not a fact:

1. **Capture a dealer session** while it changes one setting
   ([[05-Tools/Scripts/can-sniffer]], [[05-Tools/Gadgets/usb-can-adapter]]).
2. **Diff the writes** — the UDS `0x2E` payload that changed is the parameter ID
   and its encoding.
3. **Try the write without the dealer tool** — replay the `0x2E` in a session you
   established yourself. If it's rejected, the ID is session- or signature-gated,
   which is itself the finding.
4. **Probe for absent parameters** — send a read (`0x22`) for a plausible
   current-limit ID; `NRC 0x31` (request out of range) is evidence the application
   does not implement it.

A local CAN dashboard (gauge + raw frame monitor + allowlisted TX) makes steps 1
and 3 much less tedious than `candump` in a terminal; the one used for this vault
lives outside the repo and is documented in its own README.

---

## 6. Related

- [[06-Docs/Standards/Dealer Access — Free Path]] — which brands you can get into for $0
- [[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — how the session is obtained
- [[06-Docs/Standards/Motor Control Theory]] — why current limits live in firmware
- [[06-Docs/Standards/UDS (ISO 14229)]] · [[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]] — the write path
- [[02-Analysis/Notes/VESC_Based]] — the open platform where the limit is a setting

## Tags

#dealer-access #parameters #speed-limit #current-limit #can #uds #capability-matrix #ebike-firmware
