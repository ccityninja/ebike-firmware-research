---
title: "Board-Level Notes (PCB index)"
status: reference
tags: [hardware, pcb, board, index]
date_created: "2026-11-29"
---

# Board-Level Notes — PCB Index

This folder holds **board-level** documentation: what the PCB looks like, where the
test points are, which connector carries which signal, and how a board differs
between revisions. For the silicon itself use [[00-Meta/MOCs/Hardware]] (MCU
pinouts); for the enclosure workflow use [[05-Tools/Workflows/Hardware Teardown]].

## What belongs here

- Board photos with test points / debug pads annotated
- Connector pinouts (motor phase, hall, battery, display, torque sensor)
- Revision differences (same model, different PCB spin)
- Reflow/rework notes: which parts are potted, which are accessible
- Current-sense / shunt locations for power measurements

## Naming

`03-Hardware/PCB/<Board Name> (rev).md` — e.g. `Bafang BBS02 Controller (rev B).md`.
Start from [[00-Meta/Templates/MCU Pinout]] for the pin table and add a board photo
section above it.

## Boards documented so far

_None yet._ The per-brand notes carry hardware detail inline until a board gets its
own page; see the "Where the per-brand hardware lives" table in
[[00-Meta/MOCs/Hardware]].
