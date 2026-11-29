---
title: "Workflow — Hardware Teardown"
status: draft
tags: [workflow, hardware, teardown]
date_created: "2026-11-28"
related:
  - "[[05-Tools/Workflows/Firmware Extraction]]"
  - "[[05-Tools/Gadgets/logic-analyzer]]"
  - "[[05-Tools/Gadgets/bus-pirate]]"
---

# Workflow — Hardware Teardown

**Goal:** Open an e-bike drive unit / controller / battery safely, and reach the MCU, debug port, and comms lines so extraction and analysis can start.

> **The method in one sentence.** Kill the power and discharge the caps, identify and photograph the unit, open it without destroying the label or connector evidence, locate the debug/comm test points, and record everything in a way that's reproducible.

---

## Safety first (read this, then act)

- **Disconnect the battery** before opening anything. On a drive unit, the battery is the power source; on a battery pack, the cells are the hazard.
- **Discharge the DC-link capacitors.** Motor controllers hold large electrolytics (often 470–1000 µF) charged to 36–52 V that persist for minutes. **Verify 0 V with a multimeter** across B+/B− before touching the board. This is not optional — a charged cap across a ring or a tool is a real shock/short risk.
- **ESD mat + strap.** Modern MCUs die from static you can't feel.
- **Battery packs: respect the cells.** Lithium cells can dump tens of amps if shorted; tape over the balance leads and use insulated tools. Never bridge a cell with a screwdriver.
- **Potting/resin = solvents or heat, both hazardous** — work ventilated.

---

## Phase 1 — Identify and record the unit

1. **Photograph the label** before anything: model, serial, voltage, wattage, revision, certification marks. This is the only way to re-derive the correct cable/baud/config after a reset.
2. **Photograph every connector** and count pins + keying. Connector families tell you a lot:

| Connector | Typical user |
|---|---|
| **HIGO** (mini-B/8-pin round) | Bafang, many Chinese drives |
| **Rosenberger / Julet** | Bosch, higher-end EU drives |
| **XT60 / XT90 / Anderson** | DIY battery power |
| **JST-SM / JST-PH** | KT displays, throttles, PAS |
| **Molex / AMP Superseal** | automotive-grade controllers |

3. Note the **wiring colours** per connector — they're documented per-brand in the notes (e.g. VOTOL §2 has the full debug/throttle/gear colour table) and are your map when continuity-testing later.

---

## Phase 2 — Open the case

- **Screwed:** remove all screws first (often **Torx / security Torx** with a centre pin — have the security bit set). Look for screws under labels, feet, or the rubber grommets.
- **Ultrasonic-welded / glued seam:** a **heat gun + plastic spudger** works the seam; go slow, it's the "one wrong move cracks the shell" step. Some units (Ananda drives) are gasketed and glued — expect the gasket to be sacrificial.
- **Potted (resin-filled):** this is the worst case. The resin must be removed to reach the board — mechanical picking for soft potting, or a solvent soak for hard epoxy (slow, hours–days). **Potted BMSs are common in Bosch/Brose packs** and are why those are "replace the BMS" rather than "dump the MCU" targets in practice.
- **Photograph the PCB top and bottom** before disturbing anything — a photo preserves the *original* state for the documentation phase.

---

## Phase 3 — Locate the MCU and debug/comm points

1. **Find the MCU.** Read the marking (may need a magnifier / light angle). Cross-reference [[03-Hardware/MCU/STM32F103xB Pinout]] or the datasheet for the part.
2. **Look for labeled test points / headers.** Common silkscreen labels:

```
SWD  SWDIO  SWCLK  DIO  CLK  RST     ← ARM SWD / STM8 SWIM
TX  RX  TXD  RXD                     ← UART
CANH  CANL                           ← CAN
SDA  SCL                            ← SMBus/I²C
GND  3V3  5V  VCC                    ← power
BOOT0  BOOT1                         ← STM32 boot mode pins
```

3. **Unlabeled pads → continuity-test** them to the MCU pins using the datasheet pin map. A multimeter in continuity mode against the known SWD/SWIM/UART pins is the reliable way to identify bare pads. The [[03-Hardware/JTAG/STM32 SWD Pinout]] note has the standard SWD pinout.
4. **Identify the comms bus electrically** (before assuming): 60 Ω across a pair = CAN; pull-up + idle-high clock = SMBus; single data line = UART. See [[05-Tools/Workflows/BMS Protocol Reverse Engineering]] §1.

**Where the test points usually hide, per brand:**

| Brand | Where the ingress is |
|---|---|
| TSDZ2/KT | SWIM pads on the PCB, often silk-screened |
| Bafang BBS | UART on the motor harness / display connector |
| VOTOL | 4-pin debug port (5V/GND/RXD/TXD) — documented |
| Bosch/Brose | potted, no exposed debug; ingress is CAN/UART on the harness |
| VESC | USB (native) |

---

## Phase 4 — Document (the reproducible record)

Fill in the templates — [[00-Meta/Templates/Firmware Analysis]] and [[00-Meta/Templates/MCU Pinout]] — with:

1. Label photo + model/serial/voltage/rev.
2. Connector pinout (colour → function → confirmed by continuity).
3. MCU part number + package.
4. Debug/comm test points found (and *how* — label vs continuity-traced).
5. Photos of the PCB both sides, original and post-teardown.

**The documentation is the deliverable.** A teardown without a recorded pinout and photo set is a teardown you'll have to redo.

---

## Tools

- [[05-Tools/Gadgets/logic-analyzer]] — bus identification
- [[05-Tools/Gadgets/bus-pirate]] — SMBus/UART probe
- Multimeter (continuity + voltage), ESD mat/strap, security Torx set, heat gun, plastic spudger, magnifier/loupe, insulated tools for battery work

## Next

- [[05-Tools/Workflows/Firmware Extraction]] — dump the MCU you just reached
- [[05-Tools/Workflows/BMS Protocol Reverse Engineering]] — decode the bus you just identified

## Tags

#workflow #hardware #teardown #ebike-firmware
