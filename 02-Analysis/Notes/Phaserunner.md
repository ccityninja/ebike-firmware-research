---
title: Grin Phaserunner / Baserunner — ASI-based FOC Controller, CA3 Integration & Limits
vendor: "Grin Technologies (hardware lineage: Accelerated Systems Inc.)"
mcu: "ASI BAC-class MCU (STM32/Renesas family; see ASI_Accel note)"
bus: "CAN (to Cycle Analyst CA3), serial config via BACDoor/Phaserunner Suite"
status: active-research
tags: [ebike, firmware, phaserunner, baserunner, grin, asi, ca3, can]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** The Phaserunner (and its smaller sibling, the
> Baserunner) is a high-quality motor controller sold by Grin Technologies —
> it's really an ASI controller with Grin's polish on top. **You don't flash
> it with custom firmware — you tune it with free software** (Phaserunner
> Suite) over a serial cable, and it has a *two-layer* speed limit (the CA3
> display *and* the controller itself). Derestricting means changing settings
> in both places. No soldering, no special hardware — just a cable and a
> laptop.

**Grin Technologies** (Vancouver, `ebikes.ca`) sells the **Phaserunner** and **Baserunner** as their flagship field-oriented controllers. The hardware is **ASI BAC-derived** — Grin licenses/rebrands the BAC platform and wraps it in their own documentation, harnesses, and the **Cycle Analyst** ecosystem. This is the single most important fact about the family: *the Phaserunner note is the ASI note, plus Grin's application layer and minus ASI's OEM lock-outs.*

| Product | Lineage / class | Typical use | Key trait |
|---|---|---|---|
| **Phaserunner V1/V2** | early ASI | 36–72 V, ~25 A | First gen, limited to ASI tooling |
| **Phaserunner V3** | ASI BAC | 36–72 V, ~25–35 A | The workhorse; FOC, regen, CA3 CAN |
| **Phaserunner V6** (current) | ASI-derived | 36–72 V, higher current | Current manual (`Phaserunner_V6_Manual.pdf`) |
| **Baserunner** | ASI-derived, smaller | 36–52 V, ~20 A | Compact; same parameter model |
| **Baserunner Z9** | ASI-derived | 36–72 V | Larger Baserunner variant |
| **Cycle Analyst CA3-DP** | Grin, not ASI | — | The display/computer that talks to it over CAN |

The Phaserunner's defining integration is the **Cycle Analyst (CA3)**: a full-featured cycle computer and *power-limiting supervisor* that speaks to the controller over CAN. The CA3 is the reason the Phaserunner is the "professional DIY" choice even though it is less powerful than a VESC: the CA3 gives you a configurable power/current/speed limit that is enforced *outside* the controller, with a screen, logging, and a throttle pass-through.

**Manual (current):** `https://ebikes.ca/product-info/grin-products/phaserunner.html` (hosts the V6 manual PDF) — Grin's own document; the authoritative source for wiring, parameters, and the CA3 integration.

# 2. Module Comms Topology

```
                    ┌──────────────────────────────────────────────┐
                    │        PHASERUNNER (ASI/BAC derived)          │
                    │                                              │
   B+ ─────────────►│  ┌──────────────┐  6×PWM   ┌────────────┐   │
   B− ─────────────►│  │  ASI MCU     │─────────►│ 3-phase    │───┼──► motor
                    │  │  FOC         │          │  bridge    │   │
                    │  └──┬────┬───┬──┘          └─────┬──────┘   │
                    │   CAN   │  serial  phase shunts     │        │
                    └─────┼───┼───────────────────────────┼────────┘
                          │   │                           │
              ┌───────────▼┐ ┌▼──────────────┐ ┌─────────▼────────┐
              │ CA3-DP     │ │ Phaserunner   │ │ Hall / encoder   │
              │ (display)  │ │ Suite (USB)   │ │ Throttle 0-5V    │
              │            │ │ config        │ │ Brake analog/sw  │
              │ enforces   │ └───────────────┘ │ Temp NTC         │
              │ power limit│                   │ Torque sensor    │
              └──────┬─────┘                   └──────────────────┘
                     │
              ┌──────▼──────┐
              │ Throttle    │  (CA3 can sit between throttle and
              │ pass-through│   controller, clamping the signal)
              └─────────────┘
```

**The structural distinction from a bare ASI BAC:** the CA3 is a *policy layer* that sits in the signal path. It can cap power, current, speed and low-voltage cutoff independently of the controller's own limits, and it logs all of it. That means a Phaserunner build's effective derestriction surface is spread across **two** parameter sets — controller and CA3 — and people routinely derestrict the controller and then wonder why the bike still cuts at 32 km/h.

# 3. Bus Protocols

## 3.1 CAN — Phaserunner ↔ CA3

The Phaserunner speaks to the CA3 over CAN. The exact frame set is Grin/ASI-specific rather than standard CANopen, and it is documented in the CA3 manual (`ebikes.ca` CA3 docs) and the Phaserunner manual rather than published as a bare frame table. What is operationally certain:

- It is **CAN 2.0B**, extended IDs, on a two-node bus — so 120 Ω termination at each end (or one at the controller, one at the CA3) and a short stub.
- The CA3 is the **master of policy**: it sends throttle/current setpoints and reads back voltage, current, speed, temperature.
- The controller's own CANopen stack (see the `ASI_Accel` note) remains available for a BMS or a second device if you leave room on the bus.

```bash
# Bring up and confirm the two-node bus
sudo ip link set can0 up type can bitrate 500000
candump -tz can0 | head -40
# You should see two distinct periodic groups: CA3→controller setpoints
# and controller→CA3 status. Note both source IDs.
```

If you want to build a replacement display or a data logger, capture one full ride and treat it as the interface spec — the same broadcast-log method as the Kelly note. Do not assume ASI CANopen object numbers apply here; Grin's application layer is its own map.

## 3.2 Serial — configuration

Configuration is via **Grin's Phaserunner Suite** over a USB-serial link (an ASI-lineage serial parameter protocol). It exposes the BAC parameter tree (motor, limits, throttle, brake, protections) in Grin's own UI. Export/import of parameters works as with BACDoor, and the export file is the backup artefact.

```bash
# Capture the serial config session (tool-independent backup)
socat -d -d -x /dev/ttyUSB0,raw,echo=0 PTY,link=/tmp/pr_pty,raw,echo=0
# point Phaserunner Suite at /tmp/pr_pty; run Read All; save the hex dump
```

# 4. Firmware

**Closed source**, inherited from ASI. Grin distributes firmware updates through their site/support and the Phaserunner Suite can flash a controller when Grin ships a matching binary. There is no community port and no source.

What you *can* do, and what matters:

1. **Record the firmware version** from the Suite before touching anything — Grin's support asks for it, and a rollback needs a matching binary.
2. **Use the Suite's own motor detection** (the ASI FOC commissioning routine) rather than hand-entering inductance/flux. The ASI auto-detect is good; hand-entering is the main cause of noisy/growly Phaserunner builds.
3. **Treat the CA3 as programmable firmware.** The CA3 has its own settings tree (limits, throttle ramping, aux inputs, screen layout) — that is where a lot of the "firmware-like" behaviour actually lives.

# 5. Hardware Details

- **PCB:** 4-layer, MOSFETs on a thermally serious layout; the Baserunner is the compact derivative with the same control board concept in a smaller power stage.
- **Power stage:** 6 × N-channel MOSFETs; three-shunt phase-current sensing (the ASI signature) — this is what makes the FOC and the smooth, quiet operation Grin markets.
- **Sensing:** phase currents, bus voltage, FET and motor NTC, hall inputs, encoder, 0–5 V throttle (or CA3-clamped throttle), analog brake, switch brake, and torque-sensor input on supported builds.
- **Comms:** CAN (to CA3 and optionally a BMS), USB-serial for the Suite.
- **Harness:** Grin's harnesses are the practical differentiator — labelled, connectorised, and documented per bike type (hub, mid-drive, direct-drive). Buying the harness is worth more than the controller for a first build.

# 6. MCU & Chipset

Inherited from ASI (see `ASI_Accel.md` §6): a proprietary/undocumented 32-bit part in the STM32/Renesas class, sufficient for three-shunt FOC at typical e-bike PWM rates with a CAN peripheral and a large parameter store. Grin does not publish the part; the Suite's firmware-version string is the only identification exposed to the user.

The practical point for a researcher: **there is no debug port to attack.** The only ingress is the suite's serial link and the CAN bus. This is a *configure*, not *hack*, platform — which is exactly what makes it reliable.

# 7. Debug & Extraction

## 7.1 Suite parameter export (the supported path)

```
1. USB-serial to the controller's programming port. Controller powered.
2. Phaserunner Suite → Connect → Read All.
3. Export parameters → save with the firmware version in the filename.
4. Record: firmware version, hardware revision, motor detection values
   (resistance, inductance, flux linkage, hall table) — these are the
   numbers you cannot regenerate without the motor in front of you.
```

## 7.2 Serial capture

```bash
socat -d -d -x /dev/ttyUSB0,raw,echo=0 PTY,link=/tmp/pr_pty,raw,echo=0
# In another shell:
socat -u /tmp/pr_pty /tmp/pr_capture.log      # mirror whatever the suite does
```

## 7.3 CAN capture

See §3.1. A full ride log plus a "CA3 settings change → re-log → diff" cycle maps the CA3's frame contents.

## 7.4 Firmware readout

Not pursued: no published debug header, readout protection expected. The Suite's firmware version string plus an exported parameter file is the achievable and sufficient "extraction" for this platform.

# 8. Speed Limiter Derestriction

**Two places, both must be addressed.** This is the recurring Phaserunner failure mode: the controller is derestricted and the bike still cuts, because the CA3 is separately clamped.

| Layer | Where | Field |
|---|---|---|
| **CA3** (policy) | CA3 Setup → **Speed Limiter** | Sets a hard km/h ceiling based on wheel circumference and speed signal. If it is enabled, it wins regardless of the controller |
| **CA3** | CA3 Setup → Power / Current Limiter | Can also stop you early under load ("won't go past 30 km/h uphill") |
| **Controller** (physics) | Phaserunner Suite → Motor | `Max Speed` / `Max RPM`, `Pole pairs`, wheel diameter |
| **Controller** | Phaserunner Suite → Limits | `Max Motor Current`, `Max Battery Current`, `Max Regen` |
| **Motor** (real ceiling) | hardware | back-EMF and thermal |

If the bike cuts at a suspiciously round road speed with the controller limits wide open, the CA3 speed limiter is enabled. **Set it to 0 / disabled** rather than to a high number on models where the field is a hard cap.

**Physical ceiling:** Grin's own guidance for the Phaserunner is that the controller is *not* the limit on a direct-drive hub — the wheel, the motor winding and its thermal mass are. A CA3 log with `Motor temp` and `Power` over a hill climb answers "can I derestrict this" better than any parameter table.

# 9. Throttle & Power Tuning

Three stacked layers, all configurable:

1. **CA3 throttle shaping** — ramping, dead zones, and the aux-input curves. The CA3 can sit inline on the throttle wire and reshape the signal before the controller sees it.
2. **CA3 limits** — power (W), current (A), speed (km/h), and low-voltage. These are the numbers you can change mid-ride from the screen without a laptop.
3. **Controller limits and FOC gains** — via the Suite, including the motor-detect values and the current loop.

The CA3's power-based limiting is the standout: setting a watts cap rather than an amps cap makes the bike behave consistently from full pack to empty, which is the practical difference between "fast but dies at 50 %" and "fast all day."

# 10. BMS & Charger Handshake Elimination

- **No BMS handshake on the standard Grin build.** The Phaserunner's protections are voltage and current based, set in the Suite (`Overvoltage`, `Undervoltage`, current limits) and enforced by the CA3's low-voltage cutoff if enabled.
- **The CA3 is the LVC that matters.** If a Grin build appears to have "battery issues," it is far more often the CA3's LVC setting than a controller fault.
- **Charging is out-of-band**, through the pack's BMS — identical to ASI, Kelly, KT and TSDZ2.
- **CAN BMS is optional.** You can attach a CAN BMS to the bus (ASI CANopen stack), but nothing in the control path requires it. Leave room on the bus, or don't fit one.

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | Phaserunner ≈36–72 V; Baserunner ≈36–52 V (check the specific model) |
| Current | per model; set `Max Battery Current` in the Suite and the CA3 power cap |
| Chemistry | any; set OV/UV/LVC per cell |
| Connector | 2 wires (Grin harness typically XT60/XT90 or Anderson) |
| Data | none; CAN BMS optional |

The only genuine integration work is the CA3's power and LVC settings, and the Grin harness (which is labelled for exactly this).

# 12. Third-Party Charger Support

Not in the charge path. Any CC/CV charger matched to the pack. The regen caveat is the same as ASI: set `Max Regen` and the overvoltage limit so regen tapers before a full pack trips OV — and the CA3 can additionally cap regen via its limits.

# 13. Full Install & Use Manual

## 13.1 Bench bring-up

```
1. Assemble on a stand with the Grin harness (or hand-wire: B+/B−, 3 phases,
   halls, throttle, CA3 CAN, USB-serial).
2. Power from a current-limited PSU.
3. Phaserunner Suite → Connect → Read All → EXPORT (before anything).
4. Motor → run the auto-detect with the motor free to rotate. Save.
5. Record resistance, inductance, flux linkage, hall table, firmware version.
```

## 13.2 Configure (controller side)

```
Motor   : pole pairs, max RPM, sensor mode
Limits  : Max Motor Current, Max Battery Current, Max Regen
Throttle: mode, min/max volts, dead zones, curve
Brake   : analog regen %, switch brake
Protect : OV, UV, FET temp taper, motor temp taper
```

## 13.3 Configure (CA3 side)

```
Setup → Speed Limiter      : set/disable  ◄── the hidden limiter
Setup → Power/Current Limit: watts, amps
Setup → Low Voltage Cutoff : per-cell floor × series
Setup → Throttle           : ramping, dead zones
Setup → Wheel size         : circumference and pole count
```

## 13.4 First ride

Verify brake cut, regen direction, and CA3 readouts (speed, power, temps) *before* trusting them. Then a short thermal cycle with the CA3 logging, and only then raise limits. If you enable regen, confirm `Battery Voltage` on the CA3 rises but does not trip OV on a full pack.

## 13.5 Backup

Export both parameter sets, plus a `socat -x` capture of the suite session, plus a photo of the firmware version screen. Those four artefacts will rebuild any unit.

# 14. Tools & Software

| Tool | Role |
|---|---|
| **Phaserunner Suite** | Official config tool (USB-serial) — Read/Write/Export parameters |
| **Cycle Analyst (CA3) Setup** | The policy layer: limits, throttle shaping, logging |
| **Phaserunner V6 Manual** (via `ebikes.ca/product-info/grin-products/phaserunner.html`) | Authoritative wiring and parameter doc |
| **`ebikes.ca/product-info/grin-products/phaserunner.html`** | Specs and model comparison |
| **`socat`** | Capture the serial parameter protocol |
| **can-utils** | Sniff the CA3 ↔ controller CAN bus |
| **`ebikes.ca` docs / Grin support** | Firmware binaries and version matching |

# 15. ASCII Diagrams

## 15.1 Two-layer limit — why your bike still cuts

```
   Rider throttle
        │
        ▼
 ┌──────────────┐   "max 32 km/h"    ┌────────────────────┐
 │ CA3          │────────────────────►│ Phaserunner        │
 │ SPEED LIMIT  │    (it wins)        │ controller limits  │
 │ ENABLED      │                     │ wide open          │
 └──────────────┘                     └────────────────────┘
        ▲
        └── the field everybody forgets. Disable it HERE.
```

## 15.2 Signal path with the CA3 inline

```
   Throttle ──► CA3 (reshapes, clamps by power/current/speed) ──► Controller ──► motor
                   │
                   └──► screen + logging + mid-ride limit changes
```

## 15.3 CAN bus with optional BMS

```
      CA3 ──────CAN────── Phaserunner ──────CAN────── ┌ optional CAN BMS ┐
      (master)             (FOC core)                  │ cell V, temps    │
                                                        └──────────────────┘
                    120Ω at both ends; short stubs
```

# 16. References

1. `https://ebikes.ca/product-info/grin-products/phaserunner.html` — Grin Phaserunner V6 product page + manual (authoritative wiring, parameters, CA3 integration).
2. `https://ebikes.ca/product-info/grin-products/phaserunner.html` — Phaserunner product page and model comparison.
3. `https://ebikes.ca/product-info/grin-products/baserunner.html` — Baserunner.
4. `https://ebikes.ca/product-info/grin-products/cycle-analyst-3.html` — CA3-DP setup and limits.
5. `https://www.acceleratedsystems.com/` — ASI, the hardware lineage.
6. `https://support.acceleratedsystems.com/` — BACDoor (same parameter tree underneath; some sections dealer-login gated).
7. `https://manpages.debian.org/bullseye/can-utils/candump.1.en.html` — can-utils.
8. `https://endless-sphere.com/` — Phaserunner/CA3 build threads (application-level troubleshooting).
