---
title: VOTOL / SIAECOSYS (EM-50S, EM-50-4P, EM-150, EM-200) — PC Software, CAN Debug & Limits
vendor: SIAECOSYS (VOTOL brand), Wuxi
mcu: STM32F1/F4 class (per board revision; not published)
bus: UART debug port 9600 (non-CAN units) or 115200 (CAN units); CAN on CAN-capable variants
status: active-research
tags: [ebike, firmware, votol, siaecosys, em50, can]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** VOTOL is the consumer brand of a Chinese company called SIAECOSYS, and its "EM" controller line is the popular pick for home-built and light electric vehicles in the 1–8 kW range. The nice surprise: you don't have to reflash anything — you plug in a USB-to-serial "debug" cable and change settings with the vendor's PC program over a plain serial link (9600 baud on controllers without CAN, 115200 on ones with it). It's closed-source for the actual firmware (there's no public firmware download or community port), but the manual openly documents the wiring, baud rates, and a hex error-code table, and the program exposes everything you'd want: speed limit per gear, current limits, throttle curve, regeneration, and "flux weakening" (a trick that raises top speed above the motor's normal ceiling, advertised at 150 %). The honest limits: the exact chip inside isn't published, there's no SWIM/JTAG debug port, and no realistic firmware extraction — but you rarely need it, because a full parameter backup plus a capture of the serial conversation is enough to rebuild every setting, even from a Raspberry Pi. Like the others, it has no battery handshake: the only "enable" line is the ignition-style E-lock pin, and charging is out-of-band through the battery's own BMS (battery management board).

**VOTOL** is the consumer brand of **SIAECOSYS** (Wuxi, China). Their "EM" series sine-wave programmable controllers are the default choice for DIY and light-EV builds in the 1–8 kW range — QS Motor hub builds especially. They are notable in this study for two reasons: they are **genuinely programmable over a PC USB debug cable** (so no flashing is needed to change anything), and their manual documents the debug port, baud rates, and a full error-code table openly.

| Model | Voltage | Rated DC | Peak DC | Peak phase | Motor | Flux weakening | IP |
|---|---|---|---|---|---|---|---|
| **EM-50-4P** | 72 V | 50 A | 80 A | 195 A | 2000 W | 150 % | IP67 (body rated IP65 on the label art) |
| EM-50S | 72 V | 50 A | ~80 A | ~195 A | 2000 W | yes | similar |
| EM-100 | 72–96 V | 100 A | 200 A+ | — | 3–5 kW | yes | yes |
| EM-150 | 72–96 V | 150 A | — | — | 5–10 kW | yes | yes |
| EM-200 | 96 V+ | 200 A | — | — | 10 kW+ | yes | yes |

Mechanical envelope of the EM-50-4P, for reference: 181 mm long, 167 mm across the mounting face, 157 mm body, 25 mm mounting flange, 67 mm height, 94 mm, 9 mm and 6 mm boss dimensions, 10 mm features; side profile 50 / 36 / 25 / 3 mm. Weight 0.84 kg (label art says 0.96 kg — trust the scale). Construction is explicitly *"aluminum substrate scheme for efficient heat dissipation, with MOS tubes laid on the aluminum substrate and then placed on the PCB board"* — i.e. MOSFETs bonded to an aluminium IMS, not a heatsink-on-FR4 design.

**Documentation reality:** the full parameter reference lives in the **SIAECOSYS "Controller Debugging Manual"** PDF, which the retail manual points to but does not contain. From the retail manual's own tips: *"Contact the sales team to obtain the link and password for downloading the programmable software and user manuals."* The debugging manual URL is `https://manuals.plus/m/e6f93b825a5952ea2d499fabeb43f0f330e85019c096c5edbe15c4d71d223f07`.

# 2. Module Comms Topology

```
                ┌─────────────────────────────────────────────────┐
                │        VOTOL / SIAECOSYS EM SERIES               │
                │                                                 │
   B+ ─────────►│  ┌─────────────────┐  6×PWM   ┌──────────────┐ │
   B− ─────────►│  │  STM32-class    │─────────►│ MOS on Al IMS│─┼─► 3φ motor
                │  │  FOC + FW       │          └──────────────┘ │
                │  └───┬────────┬────┘                           │
                │   Debug port   │  CAN (CAN-capable variants)    │
                └──────┼─────────┼───────────────────────────────┘
                       │         │
        ┌──────────────▼──┐   ┌──▼─────────────────┐
        │ 5V / GND / RXD  │   │ Vehicle CAN bus    │
        │ / TXD   (2×4)   │   │ display, BMS, other│
        │                 │   └────────────────────┘
        │ USB-serial      │
        │ 9600 or 115200  │        ┌──────────────┐
        └─────────────────┘        │ Hall A/B/C   │
                                   │ Throttle 0-5V│
   Also on the 2×8:                │ Brake switch │
   E-lock (pin16), Display signal, │ Gear 1/3/S/P │
   Brake signal, Reverse, Kickstand│ Temp NTC     │
   Restore button, Anti-theft      └──────────────┘
```

**Debug connector pinout (documented):** `5V (Pink)`, `Negative pole (Black)`, `Debugging RXD (Blue)`, `Debugging TXD (Orange)`. That is a plain TTL serial port — **do not plug/unplug while the controller is powered on**, per the manual.

**Throttle connector (documented):** `Throttle 5V+ (Pink)`, `Throttle − (Black)`, `Throttle signal (Green)`, `Display signal (White)`, `Brake signal (Purple)`.

**Gears connector:** `Gear 3 (Black/white)`, `Negative − (Black)`, `Gear 1 (Green/white)`, `Gear Sport (Yellow/white)`, `Gear Park (Brown/white)`. The negative must be connected or gear switching does nothing.

**E-lock:** `Pin 16 (Grey/Purple)` — the ignition key line; enables/disables controller power. **Restore:** brown, double-press + long-press clears throttle/brake errors. **Back/Reverse:** grey/white to GND + throttle = reverse rotation. **Kickstand:** grey/black to GND.

# 3. Bus Protocols

## 3.1 Debug serial (the real config channel)

From the EM-50-4P manual, verbatim: *"In the software, choose the appropriate baud rate: **9600** for controllers without CAN, or **115200** for controllers with CAN."*

```
 Debug port (2×4 housing)
 ┌──────┬──────┬──────┬──────┐
 │  5V  │ GND  │ RXD  │ TXD  │   3.3/5V TTL — NOT RS-232 levels
 └──────┴──────┴──────┴──────┘
        ▲
        └── USB-serial adapter (CH340 / PL2303 / FT232), 9600 8N1 or 115200 8N1
```

The manual's driver-install notes are unusually concrete and worth keeping because the cable is almost always the failure: decompress `USB-to-serial-win10-20150814` → `YH-340 USB` → install `Setup 32.64位元`; if the port shows with a `!` in Device Manager (e.g. `PL2303HXA`), right-click → Update driver → *Browse* → pick version **3.3.10.140 (2009-11-19)** → reboot the controller software. The PL2303HXA "code 10" problem is a Windows-driver signature issue, not a cable fault.

## 3.2 CAN

CAN-capable EM variants expose CAN and use it for the display and vehicle network; the debug port remains the config channel (with the 115200 rate change). The **debug cable selection matters**: the manual says to *"select the correct USB debugging cable (with or without CAN function) for your controller"* — there are two cable types and they are not interchangeable.

Practical CAN work is identical to any other vehicle bus:

```bash
sudo ip link set can0 up type can bitrate 500000
candump -tz can0 | tee votol_can.log
# Exercise: power-on, gear 1, throttle sweep, brake, regen/reverse, shutdown
```

Because the protocol is not published, the log-plus-differential method is the reliable route: capture a baseline, change exactly one parameter in the PC software, capture again, and diff. That maps parameter → frame → byte in a few iterations.

# 4. Firmware

**Closed source, not user-flashable.** There is no published VOTOL firmware repository or community port. The "programmable" in "sine wave programmable controller" refers to the **parameter set**, accessed over the debug port with SIAECOSYS's PC software — which is fully sufficient for every tuning and derestriction goal.

What the PC software exposes (from the debugging manual's structure): throttle response, current limits (rated/peak), speed limit per gear, flux-weakening strength, hall/phase angle, phase current, regen strength, E-lock behaviour, reverse, kickstand logic, anti-theft, and an error-code readout.

**Firmware-update reality:** SIAECOSYS ships firmware with the sale ("when placing an order, provide your motor's parameters… to allow the seller to pre-adjust the controller"). There is no self-service update channel in the public documentation. Treat the shipped firmware as fixed, and treat parameter backup before edits as mandatory.

## 4.1 Error codes (documented, hex)

| Code | Name | Meaning |
|---|---|---|
| `0x11` | OTHER | Generic |
| `0x32` | ANGLE_SENSER_ERROR | Hall/angle sensor fault |
| `0x33` | OVERHEAT1 | Motor overheat |
| `0x34` | OVERHEAT2 | Radiator (controller) overheat |
| `0x35` | MOTOR_BLOCK | Motor blocked/stalled |
| `0x43` | MAIN_RELAY_FAULT | Relay error |

Blink convention from the manual: *"the high level blinks quickly and the low level blinks slowly"* — so a code is read as N fast flashes then a pause, repeated. This is a genuinely useful fault channel and better than most cheap controllers offer.

# 5. Hardware Details

- **PCB:** **aluminium substrate (IMS)** with the MOSFETs die-attached/bonded on, then mounted on the PCB — the manual calls this out as the thermal design. This is materially better than a heatsink bolted to FR4 and is why these controllers survive their ratings more often than KT/S06S boards do.
- **Power stage:** 6 or 12 MOSFETs, 72–96 V class, high peak phase current (195 A peak phase on a 50 A rated DC controller — the 2.4× ratio tells you the phase-current sensing is real, not inferred from a DC shunt).
- **Features:** flux weakening *"150 %"* on the EM-50-4P — a field-weakening implementation, which extends top speed beyond base speed at the cost of efficiency. This is a real capability that the KT/T SDZ2 class does not have.
- **I/O:** 2×8 main (throttle, display, brake, gears, reverse, kickstand, restore, E-lock, anti-theft), 2×3 hall, 2×4 debug. JST-5557-family connectors, phosphor-bronze terminals, 45–60 N pull-out spec per the manual's wiring requirements.
- **Sensors:** 3 hall, 0–5 V throttle, brake switch, 4-position gear selector, NTC temperature, plus DC and phase current sensing.

# 6. MCU & Chipset

VOTOL/SIAECOSYS does not publish the MCU. The observable constraints narrow it: 150 % flux weakening, real phase-current FOC, a documented 115200 debug port, CAN, a full parameter store, and 6-PWM output at automotive temperature — that is an **STM32F1/F4-class Cortex-M3/M4** part. Confirming it requires opening the case and reading the marking; the aluminium-IMS construction makes the MCU the only socketed/visible silicon on the control side of the board.

The user-facing consequence is the important part: **there is no SWIM/JTAG route you can rely on**, because there is no published pinout for the debug header beyond the 4-pin TTL port (which is a UART, not a debug interface). The 4-pin port is the only supported ingress.

# 7. Debug & Extraction

## 7.1 Capture the parameter protocol

The PC software speaks a binary protocol over the TTL port. Capture it once and you own a tool-independent backup:

```bash
# Bidirectional transparent tap
socat -d -d -x /dev/ttyUSB0,raw,echo=0 PTY,link=/tmp/votol_pty,raw,echo=0
# Point the VOTOL PC software at /tmp/votol_pty
# -x prints hex in both directions; run a "read all" then a single-parameter write
```

```bash
# Or a passive logic-analyser decode (safe: no risk of contention)
sigrok-cli -d <la> --channels D0,D1 --config samplerate=1m \
  -P uart:baudrate=115200:rx=D0:tx=D1 -A uart | tee votol_uart.log
```

That log is the durable artefact. It survives software-version changes and lets you rewrite parameters from a Raspberry Pi with `pyserial`.

```python
# Replay a captured parameter write from Linux, no Windows software needed
import serial, time
ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
frames = [bytes.fromhex(l.strip()) for l in open('writes.hex')]
for f in frames:
    ser.write(f); time.sleep(0.05)
    print(ser.read(64).hex())
```

## 7.2 CAN extraction

See §3.2 — differential capture is the method, because the frame map is unpublished.

## 7.3 Firmware extraction

Not a realistic objective on these units: no published debug interface, MCU unknown, and firmware is not distributed. If you need behavioural parity, the parameter dump plus the UART log is the equivalent artefact and it is fully recoverable.

# 8. Speed Limiter Derestriction

Entirely a **parameter operation** in the PC software:

| Parameter | Effect on top speed |
|---|---|
| **Speed limit per gear** | Each gear (1/2/3/Sport/Park) has its own limit; often gear 3 is factory-capped while Park is 0 |
| **Rated / peak DC current** | Indirectly: current limits torque, so below base speed they cap acceleration, not top speed |
| **Flux weakening strength** | **Directly raises top speed** above base speed. EM-50-4P advertises 150 % |
| **Motor pole pairs** | Wrong pole count mis-scales every speed reading and therefore the effective limit |
| **Wheel diameter** | Same effect |
| **Hall / phase angle** | Wrong angle costs you both efficiency *and* top-end |

The single highest-leverage field is **flux weakening**: it is the only one that moves the physical ceiling rather than the software one. The cost is efficiency and heat — the manual's own construction note (aluminium substrate) is the reason the controller can survive it.

Physical ceiling note: *"The VOTOL EM50-4P controller generally matches well with QS Motors. If using a different brand motor, be prepared to test and adjust parameters carefully."* A QS 273 or 205 with the factory parameter set is the known-good combination; a mismatched motor with aggressive flux weakening is a fast route to a `MOTOR_BLOCK` or `OVERHEAT` fault.

# 9. Throttle & Power Tuning

Exposed in the PC software: throttle low/high voltage, throttle response curve, rated and peak current, regen strength, and gear-specific limits. The 0–5 V throttle is on `Pink (5V+) / Black (−) / Green (signal)`.

Tuning order: correct the hall/phase angle → verify pole pairs and wheel diameter → set conservative current → then throttle curve → then flux weakening last. Every one of these is measurable: a wrong angle shows up immediately as current draw without torque, a wrong pole count as a speedometer that lies.

# 10. BMS & Charger Handshake Elimination

- **No BMS data line on the standard harness.** The E-lock (pin 16) is an ignition signal, not a pack-identity check; it is a switch to ground-or-battery, satisfied by a key switch or a jumper.
- **E-lock bypass:** to run without the OEM ignition wiring, tie the E-lock input to B+ through the keyswitch (or permanently, for bench work) — this is the only "enable" line in the system.
- **Charging is out-of-band**, through the pack's own BMS. The controller has no charge path and no idea a charger exists.
- **CAN-capable variants** may carry BMS frames on the vehicle bus, but the control loop runs on the controller's own voltage and current sensing. If an OEM harness gates enable on a BMS frame, capture it with `candump` and replay with `cansend` — the same method as ASI (§10 there).

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | per model (EM-50 72 V, EM-100 96 V, …) — respect the model, not the label |
| Continuous DC | rated A (50 A on EM-50-4P), peak 80 A |
| Chemistry | any; set voltage thresholds to match |
| Connector | 2 power wires + E-lock; no data |
| Data | none required |

A generic high-current pack (QS-compatible builds commonly use VTC6/21700 packs with XT90) with adequate continuous rating works. Set the low-voltage cutoff conservatively — these controllers draw real current and will pull a marginal pack below its BMS trip point under load.

# 12. Third-Party Charger Support

Not in the loop. Generic CC/CV charger to the pack's own port and BMS. The VOTOL-specific note is **regen**: if enabled, regen current must be compatible with what the pack will accept, and the controller's overvoltage protection will cut regen as voltage approaches the limit.

# 13. Full Install & Use Manual

## 13.1 Software install (Windows, per manual)

```
1. Decompress "USB-to-serial-win10-20150814", then "YH-340 USB".
2. Choose the folder for your OS (WIN7 / WIN8 / WIN10).
3. Run "Setup 32.64位元" (32/64-bit).
4. Plug in the USB debug cable.
5. If the driver fails: Device Manager → "COM and LPT" → right-click the "!" port
   (e.g. PL2303HXA) → Update driver → Browse → version 3.3.10.140 (2009-11-19).
6. Restart the controller software.
```

## 13.2 Connect

```
1. Select the correct debug cable (with or without CAN) for your controller.
2. In the software, set baud: 9600 (no CAN) / 115200 (CAN).
3. POWER OFF the controller before plugging/unplugging the debug cable.
4. Connect, then Read All → SAVE / EXPORT before editing anything.
```

## 13.3 Configure

```
Motor   : pole pairs, hall/phase angle, wheel diameter
Current : rated DC, peak DC, phase current limits
Speed   : per-gear limits, flux weakening strength
Throttle: low/high voltage, curve
Brake   : regen strength
I/O     : E-lock, reverse, kickstand, anti-theft, restore
```

## 13.4 First run

```
1. Confirm direction of rotation on a stand (swap any two phase wires if reversed,
   then re-verify hall sequence — do not just swap and ride).
2. Roll the throttle slowly and watch for smooth torque with no growling.
3. Verify the brake input cuts drive.
4. Read the error-code channel: no codes after 10 minutes of load = good.
```

## 13.5 Backup

Keep three things: the software's exported parameter file, the `socat -x` UART log, and a photograph of the label (model, voltage, current). The label is the only way to re-derive the correct cable/baud after a shop reset.

# 14. Tools & Software

| Tool | Role |
|---|---|
| **VOTOL / SIAECOSYS PC controller software** | Parameters, error codes (obtained from the seller, password-protected download) |
| **SIAECOSYS Controller Debugging Manual (PDF)** | The full parameter reference |
| **USB→TTL debug cable** (with or without CAN variant) | Physical link; **match to controller** |
| **YH-340 / PL2303 driver 3.3.10.140** | The Windows serial-driver fix |
| **`socat`** | Transparent capture of the parameter protocol |
| **`sigrok-cli` + logic analyser** | Passive UART decode at 9600/115200 |
| **can-utils** | CAN sniff/replay on CAN-capable units |
| **`pyserial`** | Replay parameter writes from Linux |

# 15. ASCII Diagrams

## 15.1 Debug port is the only ingress

```
   ┌──────────── PC (Windows) ────────────┐
   │  VOTOL / SIAECOSYS software           │
   └───────────────┬──────────────────────┘
                   │ USB
   ┌───────────────▼──────────────────────┐
   │ USB-serial adapter (CH340/PL2303)    │
   └───────────────┬──────────────────────┘
                   │ TTL 5V/GND/RXD/TXD
   ┌───────────────▼──────────────────────┐
   │ VOTOL controller  (2×4 debug housing)│
   │  baud 9600 (no CAN) / 115200 (CAN)   │
   └──────────────────────────────────────┘
   No SWIM, no JTAG, no published flashing procedure.
```

## 15.2 Speed authority chain

```
   Per-gear speed limit ──┐
   Pole pairs × wheel dia ─┼──► computed road speed ──► compare ──► cut
   Flux weakening strength ┘                                   ▲
                                                               │
                    current limits only shift the curve here ─┘
```

## 15.3 E-lock is the only enable

```
  B+ ──[key switch]──► E-lock (pin 16) ──► controller enabled
                              │
                              └── no data, no crypto, no pack identity
```

# 16. References

1. `https://manuals.plus/ae/1005008683236629` — VOTOL EM50-4P user manual (specs, wiring, connector pinouts, baud rates, driver fix, error-code table).
2. `https://manuals.plus/m/e6f93b825a5952ea2d499fabeb43f0f330e85019c096c5edbe15c4d71d223f07` — SIAECOSYS Controller Debugging Manual (full parameter reference).
3. `https://www.siaecosys.com/` — vendor site.
4. `https://manuals.plus/` — manual archive mirror used above.
5. `https://manpages.debian.org/bullseye/can-utils/candump.1.en.html` — can-utils.
6. `https://sigrok.org/wiki/Protocol_decoder:UART` — UART decoder for capturing the debug protocol.
7. `https://linux.die.net/man/1/socat` — socat PTY tap technique.
8. `https://pyserial.readthedocs.io/` — replaying captured parameter writes.
9. `https://www.qsmotor.com/` — QS Motor (the motor family VOTOL controllers are pre-tuned for).
