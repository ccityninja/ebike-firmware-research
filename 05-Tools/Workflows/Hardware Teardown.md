---
tags: [workflow, hardware, teardown]
date_created: "{{date}}"
---

# Workflow — Hardware Teardown

**Goal:** Open an e-bike drive unit / controller / battery safely to access the MCU,
debug port, and comms lines for reverse engineering.

## Safety first

- **Disconnect the battery** before opening anything.
- **Discharge capacitors** — motor controllers hold large DC-link caps that can
  carry 36–52 V for minutes after power-off. Verify 0 V with a multimeter.
- Work on an ESD mat; lithium cells in a battery pack can dump huge current if shorted.

## Phase 1 — Identify the unit

1. Read the label: model, serial, voltage, wattage, revision. Photograph it.
2. Note the connectors (HIGO, Rosenberger, XT60, Julet, Anderson) and count pins.

## Phase 2 — Open the case

1. Remove case screws (often Torx/security). Some units are ultrasonic-welded or
   potted — a heat gun + spudger for welded seams; solvent for potting (slow).
2. Photograph the PCB top and bottom before disturbing anything.

## Phase 3 — Locate the debug/comm points

1. Find the MCU (see [[MOCs/Firmware Analysis]] for the confirmed part per brand).
2. Trace SWD/SWIM/UART/CAN test points or headers. Common labels: `SWD`, `SWDIO`,
   `SWCLK`, `DIO`, `CLK`, `TX`, `RX`, `CANH`, `CANL`, `GND`, `3V3`.
3. Continuity-test unlabelled pads to the MCU pins per the datasheet.

## Phase 4 — Document

- Fill in the [[00-Meta/Templates/Firmware Analysis|Firmware Analysis template]]
  and [[00-Meta/Templates/MCU Pinout|MCU Pinout template]].

## Tools

- [[Tools/Gadgets/logic-analyzer]]
- [[Tools/Gadgets/bus-pirate]]
- Multimeter, ESD mat, Torx set, heat gun

## Next

→ [[Workflows/Firmware Extraction]]

## Tags

#workflow #hardware #teardown #ebike-firmware
