---
tags: [analysis, yamaha, pwseries, pw-x3, battery-dongle, uart, can, bms, charger-handshake, speed-unlock, derestriction, emulator]
vendor: Yamaha
system: PWseries / PW-X series / PASB6 / Giant SyncDrive
date_created: "2026-11-28"
status: research-complete
confidence: mixed (OEM-documented where cited to yamaha-motor / dealer manuals; community-sourced where cited to RECESSIM, pedelecforum, GitHub)
related:
  - "[[02-Analysis/Notes/Shimano]]"
  - "[[00-Meta/Templates/Firmware Analysis]]"
  - "[[00-Meta/MOCs/Patches]]"
  - "[[00-Meta/MOCs/Tools Index]]"
---

# Yamaha PWseries — Firmware / Hardware / Bus Protocol Research

> **⭐ TL;DR (plain English):** Of the big e-bike makers, Yamaha is the easiest to study on the battery side, because the older "3-pin" link between battery and motor (three wires: power +, power −, and one data line) is fully written down in public, is not encrypted, and even has a working open-source gadget that pretends to be a battery. Because it's the *motor* that accepts the battery on classic Yamaha systems, making a fake battery lets the motor run on just about any 24–48 V pack. Two catches matter in practice: later Giant "SyncDrive" bikes (rebadged Yamaha motors) and newer Yamaha models like the PW-X3 use a 5-pin CAN wiring instead and do **not** work with that 3-pin gadget. Also, the data timing is very strict, so the fake-battery gadget needs a temperature-stable quartz clock (a "TCXO") to stay in sync. A few small details inside the message format are still marked "meaning unknown" in the public record.

> **Scope note.** Yamaha's e-bike drive systems are the most *reverse-engineering-friendly* of the major OEMs in one critical respect: **the legacy 3-pin battery↔motor protocol is fully byte-mapped in the public record, unencrypted, and has a working open-hardware emulator.** That makes Yamaha the reference design for handshake elimination — you can read the actual code, not just a description. Everything below is sourced; `[COMMUNITY]` marks reverse-engineered claims, with the repo/thread named.
>
> **Big structural contrast with Shimano:** on Yamaha, the *motor* is the thing that accepts a battery. Emulate the battery and you can run the motor on **any** 24–48 V pack. On Shimano 1st-gen, the *battery* accepts the motor, and no public tool impersonates the pack to the motor. That asymmetry drives everything in §10.

---

## 1. Overview — product lines and what each contains

Yamaha OEM-supplies motors to itself (PAS/Haibike/Giant etc.) and sells the same hardware under the **PWseries** name. Model history is the first thing to get right, because the battery interface changed underneath it.

| Generation | Motor models | Torque | Battery interface | Display | Era |
|---|---|---|---|---|---|
| 2014-2016 | PW, PW-X (early) | 70–80 Nm | **3-pin** (B+, B-, DATA) legacy | Display A / B (simple) | UART 2400 8E1 |
| 2017-2019 | **PW-X**, PW-SE, PW-TE, PW-CE | 70–80 Nm | **3-pin** legacy | Display A/B/C | RECESSIM-era reversible |
| 2020-2022 | **PW-X2**, PW-ST (succ. PW-SE), PW-TE | 70–80 Nm | 3-pin on non-Giant; **5-pin CAN on Giant SyncDrive** | Display C / Interface X | CAN introduced for Giant |
| 2023+ | **PW-X3**, **PWseries-S2**, PW-XM | **85 Nm** (X3), **75 Nm** (S2) | **5-pin CAN** (PW-X3, S2) | Interface X / Display C | CAN-only |
| 2024+ | PWseries C2, PW-XM | 85 Nm | 5-pin CAN | Interface X | CAN-only |

Key model facts (Yamaha global spec pages):

- **PW-X3**: centre motor, 2.75 kg, 250 W rated, **85 Nm**, max assist **25 km/h** (EU spec), 5 modes (EXPW/HIGH/STD/ECO/+ECO automatic), European-spec page: `https://global.yamaha-motor.com/business/e-bike-systems/products36/pw-x3/spec.html`
- **PWseries-S2**: 75 Nm class, same Interface X controller.
- **PW-ST**: successor to PW-SE, ~100 g lighter, **first with a tilt sensor**, 4 support levels ECO+/ECO/STD/HIGH.
- **PW-CE**: city/touring tier.

**Giant SyncDrive** is a *rebadged Yamaha* with a crucial difference: Giant versions use a **5-pin CAN battery interface**, while the same Yamaha motor in a Haibike/Kalkhoff/Raymon keeps the **3-pin legacy UART**. This is the single most important practical distinction for battery work — it determines whether the dongle ecosystem applies (see §2, §10).

`[COMMUNITY — avdweb.nl, open-battery.org]`: "Giant ebikes have a special version Yamaha motor, named Syncdrive, with a CAN-bus instead of the one wire bus." And: "Later Giant engines use 5 pin Batteries that utilize CAN-Bus (which internally gets converted to the Yamaha format in the engine itself) — don't work [with the 3-pin dongle]."

---

## 2. Module communications topology

```
 ┌────────────────────────────────────────────────────────────────────────────────┐
 │                 DOMAIN A — legacy 3-pin (PW-X, X2, ST, SE, TE, CE)               │
 │                                                                                 │
 │   Battery (PASB6 / Haibike smart pack)         Motor (PW-X2 etc.)               │
 │   ┌───────────────────────┐                   ┌─────────────────────────┐      │
 │   │ BMS + fuel gauge      │  B+ (36 V) ──────►│                         │      │
 │   │ (TI host-mode AFE)    │  B- (GND) ◄──────►│  Motor MCU              │      │
 │   │ + host MCU           │  DATA ◄──5V,OD──► │  TMPM475FYFG (Cortex-M) │      │
 │   └───────────────────────┘   2400 8E1       └─────────┬───────────────┘      │
 │         ▲ 4.7kΩ pull-up (inside motor)                  │                      │
 │         │                                                │ (internally,      │
 │   ┌─────┴──────┐                                        │  converted to     │
 │   │ 3-pin conn │                                        │  Yamaha format)   │
 │   └────────────┘                                        ▼                      │
 │   DATA line = single-wire OPEN-COLLECTOR, motor pulls low per bit             │
 │   19-byte frame, ~250 ms period, checksum in B19                               │
 │   Motor acceptance window: 2–4 s, then shuts off if invalid                    │
 └────────────────────────────────────────────────────────────────────────────────┘

 ┌────────────────────────────────────────────────────────────────────────────────┐
 │              DOMAIN B — 5-pin CAN (PW-X3, PWseries-S2, PW-XM, Giant SyncDrive)  │
 │                                                                                 │
 │   Battery ◄── CAN H / CAN L / + / − / (signal) ──► Motor                        │
 │   Motor converts CAN → internal 3-pin-equivalent; display also on CAN           │
 │   Display C / Interface X ⇄ CAN (motor ↔ display)                               │
 │   Service: display USB micro-B → Yamaha Diagnostic Software (PC mode)          │
 └────────────────────────────────────────────────────────────────────────────────┘
```

From the Yamaha dealer **Service Manual for Drive Unit and Display DU-08xx** (Raymon-supplied, `https://www.raymon-bicycles.com/userdata/filegallery/original/143_my2023_yamha_eng_sm.pdf`):

> Units covered: PW-X2, PW-X2 45 (45 km/h variant), PWseries TE/ST, PWseries CE, PW-X3, PWseries S2. Display Unit (Interface X): communication unit, mounting spacer, remote switch. **Electrical component wiring diagram: 2-pin** (display side).

Topology facts that matter:

1. **DATA is a single-wire open-collector line**, not a differential pair. Pull-up is **4.7 kΩ to 5 V, located inside the motor** (`[COMMUNITY — open-battery.org authentication]`). This is why a dongle only needs to *pull the line low* — it never needs to drive a level.
2. **The display is separate from the battery.** Display talks to the motor (CAN on newer, UART on older); battery talks to the motor on the 3-pin line. Two links.
3. **On Giant SyncDrive, CAN enters the motor and is converted** internally to the Yamaha-native format. That conversion is inside the motor MCU/firmware — it's why a CAN-SyncDrive can't be fed the 3-pin frame, and vice versa.
4. **PW-X3/S2 are CAN-only for the battery** — no 3-pin path. This is the hard boundary for the dongle ecosystem.

---

## 3. Bus protocols

### 3.1 The legacy 3-pin battery link — fully specified in public

`[COMMUNITY — RECESSIM wiki, open-battery.org, pedelecforum.de "Yamaha reverse engineering" thread 39480, avdweb.nl]`

| Property | Value |
|---|---|
| Wires | **3-pin**: B+ (36 V), B− (GND), DATA |
| DATA electrical | **Open-collector, single wire**; motor pulls low to send a 0 bit |
| Pull-up | **4.7 kΩ to 5 V, inside the motor** |
| Baud | **2400 baud** |
| Framing | **8E1** — 8 data bits, **even** parity, 1 stop bit |
| Byte order | **LSB first, non-inverted** (per Logic 2 serial decode config) |
| Frame length | **19 bytes** |
| Frame period | **~250 ms** (≈ 4 Hz) |
| Timeout | Motor waits **2–4 s** for valid data then shuts off |
| Encryption | **None** |
| What the motor checks | **Checksum (byte 19) and battery-percentage byte (byte 5)** — nothing else |
| Low-power default | Battery starts in low-power: VBat at tiny current, keeps motor in standby, DATA goes high on button-press |

**Timing is strict.** `[COMMUNITY — RECESSIM; dongle source]`:

- Capture must show **164 ms** between datasets (send delay calibrated to this).
- **Bit time ≈ 417 µs** at 2400 baud; 0xFF start pattern bit measured 417 µs.
- Bit-length modifier tuned so (0xFF, first 2 bits) = **3337 µs**.
- The motor turns off if data arrives "too slow" or "makes no sense" — it does **not** just retry forever.

Because of this rigidity, the dongle **must use an external TCXO**, not the ATtiny85 internal oscillator: "The Yamaha system is quite strict about timings, the internal oscillator might drift when temperature changes and it stops working."

### 3.2 The 19-byte frame — byte-for-byte map

`[COMMUNITY — RECESSIM wiki + Tobi_36/Cosas on pedelecforum.de]`

| Byte | Field | Encoding |
|---|---|---|
| **B1** | fixed | `0xFF` |
| **B2** | fixed | `0xFF` |
| **B3** | fixed | `0x0E` |
| **B4** | fixed | `0x06` |
| **B5** | **battery %** | 0–100 (`0x64` = 100%) — **checked by motor** |
| **B6** | flag | `0x10` or `0x19` (meaning unknown) |
| **B7, B8** | **temperature** | `°C = ((B7·256 + B8) · 0.05)`, two's complement for negatives |
| **B9, B10** | **voltage** | `V = ((B9·256 + B10) · 0.05)` |
| **B11** | **capacity class** | `0x2A` = 400 Wh, `0x35` = 500 Wh, `0x54` = 800 Wh |
| **B12** | fixed | `0xF8` |
| **B13** | fixed | `0x01` |
| **B14** | charger detect | `0x24` = no charger connected, `0x00` = charger connected |
| **B15** | fixed | `0x17` |
| **B16** | **LED state** | binary: `1111 0000` = all 4 LEDs, `1100 0000` = 2/4 |
| **B17, B18** | **current** | `mA = (B17·256 + B18)` |
| **B19** | **checksum** | see below |

**Checksum algorithm (C, verbatim from RECESSIM):**

```c
b19 = ((b1 - b2 - b3 - b4 - b5 - b6 - b7 - b8 - b9 - b10
        - b11 - b12 - b13 - b14 - b15 - b16 - b17 - b18) % 256) + 256;
```

> Note the `+256`: this converts a potentially-negative mod result into a positive byte. In practice, with the fixed bytes, compute in `int` and mask to `unsigned char` after the `+ 256 % 256` wrap.

**Worked default frame** (from the dongle source, "100% 19.15 °C 38 V 400 Wh 1024 mA"):

```
0xFF, 0xFF, 0x0E, 0x06, 0x64, 0x19, 0x01, 0x7F, 0x02, 0xF8, 0x2A, 0xF8, 0x01, 0x18, 0x11, 0xF0, 0x04, 0x00, [B19]
```

Decode: B5=0x64→100%; B7=0x01,B8=0x7F → (256+127)·0.05 = 19.15 °C; B9=0x02,B10=0xF8 → (512+248)·0.05 = 38.0 V; B11=0x2A→400 Wh; B14=0x18→ (not 0x24) charger "connected" per the dongle default; B16=0xF0→all 4 LEDs; B17=0x04,B18=0x00 → 1024 mA. Then B19 computed by the formula.

**The critical consequence: the motor checks only two bytes.** "Fortunately it doesn't check anything except checksum and battery percentage. You can basically send anything in Current, Temperature and Voltage. It doesn't care."

That is the whole security model on the legacy link. Which means the emulator is trivial: a fixed 19-byte string on a 250 ms cadence, with a valid checksum, will keep the motor awake and accepting power.

### 3.3 CAN (PW-X3 / S2 / SyncDrive)

`[COMMUNITY — bobmorane83/Giant-CanBus; VOLspeed; avdweb]`

- PW-X3, S2, and Giant SyncDrive use a **5-pin battery interface**: +, −, CAN H, CAN L, (signal/other).
- Display↔motor is **CAN** on all PW-ST/X3/S2 — "As with the other Yamaha PW-X, PW-SE, PW-TE motors, the PW-ST also communicates with the display via a CAN bus. The same displays are also used: A, C, Interface X."
- Giant Trance E+1 Pro (2019) reverse-engineering exists: `https://github.com/bobmorane83/Giant-CanBus` (Python; CAN captures from a Giant eBike). This is the best public starting point for the SyncDrive CAN side.
- **No public byte-level auth map for PW-X3 CAN** — open-battery.org is explicit: CAN systems "cannot be emulated and substitution is off the table." Treat PW-X3/S2 battery emulation as research-open.

---

## 4. Firmware — distribution, tools, updates

### 4.1 Official firmware / diagnostic software

`[COMMUNITY-dealer — open-battery.org service tools page, device.report manual, EMTB Forums]`

| Tool | Type | How it connects | Capabilities | Limits |
|---|---|---|---|---|
| **Yamaha e-Bike Diagnostic Software** (v1/v2) | **Free Windows PC software — not a dongle** | 36 V PW systems: **display's USB micro-B port**; no CAN interface needed | Read malfunction codes + freeze-frame; read battery residual capacity + total charge cycles from BMC | **Cannot** show state-of-health/deterioration; **cannot** reset/recalibrate/pair the battery; on many bikes **cannot read the battery at all** (comms error on Simplo/Trendpower and many PASB6/PW-X3 packs) |
| Yamaha dealer service | Dealer | Dealer tool | Component replacement, error clear | PW-X3 fault-history clear can fail |
| Service manual DU-08xx | PDF | — | Wiring, 2-pin diagram, service procedures | — |

**Entering PC mode on the display:** hold **assist-down** + **power** together for **>2 seconds** until the display shows `Pc` or `USB PC CONN` (`[COMMUNITY]`).

**There is no published Yamaha part number or price** for the diagnostic software; it is dealer-distributed and has reached independents informally.

### 4.2 In-display error-log clear (no PC needed)

`[COMMUNITY — open-battery.org authentication page; Liofit Er71]`

```
1. Power on; hold power until display enters diagnostic mode: shows "d"
2. Select mode 3 with arrow buttons
3. Hold DOWN arrow ~2 s → enters error log
4. Clear log: LIGHT button + UP/DOWN together until display reads "E0"
   (a stored Er71 shows as "E71" here)
```

This clears the **drive unit's** error record only. It does **not** reset anything inside the battery BMS.

### 4.3 Firmware update mechanics

- **Motor firmware** is updated via the Yamaha diagnostic tool / dealer path, and on Giant bikes via Giant's own app. There is **no consumer "pick a version" channel**, same as Shimano.
- **The BMS firmware is not consumer-updatable** and the dealer tool cannot recalibrate it — "the software's read-only relationship with the battery is exactly why a recelled pack cannot be recalibrated in software and must be cycled physically."
- **Derestriction devices interact with firmware by spoofing, not patching** (see §8) — they do not touch motor flash. This is why "VOLspeed is fully tested on the most recent Yamaha firmware" while SpeedBox has had "compatibility issues with the most recent firmware updates."

### 4.4 Static analysis targets (if you dump the motor)

The PW-X2 MCU (**TMPM475FYFG**, §6) flash is the analysis target. What to look for:

- **Speed cut-off compare** near 25.0 (`0x41C80000`) / 45.0 / 32.19, in the assist-enable path.
- **CAN/3-pin conversion** routines on SyncDrive (CAN→internal frame).
- **Battery acceptance check** — on legacy firmware this only compares B5 and B19 (§3.2); confirm against the image.
- **Display protocol table** (CAN IDs to display fields).

---

## 5. Hardware — drive unit internals

### 5.1 PW-X2 teardown (the best-documented Yamaha motor)

`[COMMUNITY — avdweb.nl "Yamaha PW-X2 mid-drive motor tear down"]`

| Element | Detail |
|---|---|
| Weight | **3.122 kg** |
| Rating | **250 W, 70 Nm** (PW-X2 / PW-X) |
| Motor | BLDC, planetary reduction |
| Gear train | **85/13 × 54/8 = 44.13:1** ratio; motor speed at 100 cadence ≈ **4413 rpm** |
| Gears | G1 8t steel, G2 **54t nylon**, G3 13t steel, G4 **54t nylon** — the **nylon gears are the known weak point** |
| Freewheels | **Two**: 56 mm and 32 mm — allows motor to drive rear wheel without pedals turning (zero-cadence support) |
| Housing | Liquid gasket — **must be renewed** on reassembly |
| Thermal pads | **1 mm** Bergquist Gap Pad TGP 1000VOUS (viscoelastic, reusable-ish); two thicknesses present |
| Connectors | **JST JWPF series**, 2 mm pitch, waterproof, wire-to-wire |

The two-freewheel design (vs Bosch's single) is why Yamaha can do zero-cadence assist — and why the torque path has more losses when pedalling unassisted (gears 3 and 4 still turn).

### 5.2 Board-level block diagram (PW-X2)

```
   ┌────────────── motor control board ──────────────────────────────┐
   │                                                                  │
   │   TMPM475FYFG  ── 3-phase PWM ──► L6387ED (IC430) gate driver    │
   │   (Cortex-M, 256 KB flash)              │                        │
   │        │                                ▼                        │
   │        │                       6× TPH2R608NH MOSFETs             │
   │        │                       (2.1 mΩ, 75 V, 150 A)             │
   │        │                                │                        │
   │        │                         3-phase to motor                │
   │        │                                │                        │
   │        │   ACS723 Hall current sensor (IC510)                     │
   │        │        │                        │                        │
   │        │        └──── current feedback ─┘                        │
   │        │                                                         │
   │   ├── torque sensor board (strain gauge at BB, separate PCB)     │
   │   ├── 3-pin DATA line (open collector) → battery                 │
   │   ├── CAN (PW-X3/S2/SyncDrive) → display + battery               │
   │   └── 12 V / logic rails from pack 36 V                          │
   └──────────────────────────────────────────────────────────────────┘
```

The motor-control stack is entirely **generic, off-the-shelf**: Toshiba Cortex-M MCU + ST gate driver + Toshiba MOSFETs + Allegro current sensor. There is **no custom silicon** and **no secure element** on the PW-X2 board — consistent with the unencrypted battery link.

### 5.3 Torque sensor

Separate small PCB at the bottom bracket, strain-gauge-based. Signal conditions into the MCU. Tuning the motor (rewinding) is documented; the torque sensor itself is not a documented bypass target but is the *input* any "throttle" hack would have to synthesise (§9).

---

## 6. MCU & chipset — CONFIRMED part numbers

`[COMMUNITY — avdweb.nl PW-X2 teardown with die photos]`

| Ref | Part | Role | Key specs |
|---|---|---|---|
| **MCU** | **Toshiba TMPM475FYFG** | Main motor control / comms MCU | **32-bit ARM Cortex-M**, **256 KB flash**, **18 KB RAM**, CAN controller, 1 µs 12-bit ADCs, high-speed PWM for BLDC |
| **IC510** | **Allegro ACS723** | Hall-effect current sensor | Motor phase current feedback |
| **IC430** | **ST L6387ED** | High-voltage high/low-side gate driver | Drives the MOSFET bridge |
| **MOSFETs** | **Toshiba TPH2R608NH** ×6 | 3-phase inverter | **2.1 mΩ**, 75 V, 150 A |

**This is the single most valuable hardware fact for firmware RE on Yamaha:** the MCU is a **known ARM Cortex-M with a documented debug interface**. That means SWD is available, standard OpenOCD/J-Link/Ghidra tooling applies, and there is no exotic instruction set to learn — unlike Shimano where the MCU family is unconfirmed.

**Battery side (PASB6 / Haibike smart pack):**
`[COMMUNITY — open-battery.org]`

| Element | Detail |
|---|---|
| BMS type | **TI fuel-gauge BMS running in host mode** |
| Failure mode | Latches a **non-recoverable "AFE Fault"** if any cell group <≈2.5 V or if it loses sight of the cells | 
| Implication | Deep-discharge / cell-disconnect with pack live = brick |

> The PASB6 BMS is a **TI fuel gauge + AFE in host mode** — the same architectural pattern as Shimano's Renesas+BQ77PL900, but a different TI part family. Neither brand puts the auth in the protection chip; both put it in the host MCU.

---

## 7. Debug & extraction

### 7.1 Motor MCU — SWD is the front door

Because the MCU is **TMPM475FYFG (Cortex-M)**, the debug route is standard and reliable:

```bash
# 1. Locate the 4-pad SWD cluster on the motor control board (likely 1.27 mm pitch)
#    Pads: SWDIO, SWCLK, GND, nRESET (+ VCC/3V3 ref)
# 2. Connect J-Link / ST-Link / Black Magic Probe
# 3. Dump flash with OpenOCD (target config for TMPM4xx; adapt from cortex_m generic)
openocd -f interface/jlink.cfg -f target/armv7m.cfg \
  -c "adapter speed 1000; init; halt; \
      dump_image /tmp/yamaha_pwx2.bin 0x00000000 0x40000; shutdown"
# 256 KB flash -> 0x40000 bytes

# 4. Identify
file /tmp/yamaha_pwx2.bin
strings -a -n 5 /tmp/yamaha_pwx2.bin | grep -Ei 'ver|fw|limit|speed|assist|bat'

# 5. Load in Ghidra: ARM:LE:32:Cortex, base 0x00000000 (TMPM4 flash base)
```

**If the part is read-protected** (Toshiba security bit / read-out disable), the routes are:

| Route | Method |
|---|---|
| Firmware update capture | Intercept dealer-tool motor update over CAN/display link; capture the image it pushes |
| Bootloader read | If the Toshiba bootloader exposes a read op, abuse it over the CAN/display link |
| Glitch | ChipWhisperer voltage glitch on VDD during read attempt |
| Decap | Last resort |

### 7.2 The battery side is not a firmware target

The point of Yamaha's design is you **do not need** to touch the battery BMS to run a third-party pack on a legacy bike — you emulate it at the wire (§10). That is *much* lower risk than attacking the BMS firmware, and it's reversible.

---

## 8. Speed limiter — regional limits, derestriction, devices

### 8.1 Regional limits

| Region | Max assist | Notes |
|---|---|---|
| EU / EN15194 | **25 km/h** | Yamaha EU spec page states 25 km/h for PW-X3 |
| US Class 1 | 20 mph ≈ 32.19 km/h | |
| US Class 3 | 28 mph ≈ 45.06 km/h | Some Yamaha US models are Class 3 |
| Japan | **24 km/h** | Tightest; PAS Babby noted problems with dongle |
| AU / NZ | 25 km/h | EN15194-aligned |

Yamaha also ships **"PW-X2 45"** — a **factory 45 km/h variant** for speed-pedelec markets (listed in the DU-08xx service manual). That's a legitimate way to get >25 km/h without a derestrictor: fit a 45 km/h-certified motor variant (it needs registration/insurance/helmet in most markets).

### 8.2 Derestriction — the device landscape

Yamaha derestriction is overwhelmingly **plug-in module**, not firmware patch. Two families:

| Device | Vendor | Motors | Mechanism | Notable |
|---|---|---|---|---|
| **VOLspeed V3 / V4** | VOLspeed (DE) | PW-X, X2, ST, TE, CE, SE; PW-X3/S2 | Speed-signal interception/scaling | Configurable max up to **45 km/h (28 mph)** via display buttons; auto-off on power cycle; **fully tested on latest Yamaha firmware** |
| **SpeedBox 3.3 / 3.3B / 3.1** | SpeedBox (HU) | PW-X3, PW-S2, PW-XM | Bus-side spoof | Max speed in **5 km/h increments** via app (3.3B/3.3); does **not** falsify speed/odo/average; 3.3B has BLE + lifetime warranty; **had compat issues with recent Yamaha firmware** |
| **Eplus Advanced Tuning** | eplus (IT) | PW-X3 / S2, PW-X/X2/SE/TE/ST | Internal crankcase module | Removes 25 km/h lock; theoretical assist to **75 km/h**; hidden inside motor cover; plug connectors |
| **MBIQ-P** | Markus Bender (DE) | PW-X3, Giant SyncDrive 2 Pro | Module | Documented manual `BA-MBIQ_PW-X3_SD2P_en.pdf`; install requires removing engine cover, unplug cable, connect module |
| **sIMPLEk** | sIMPLEk (DE) | Various | Speed-signal scaling | |
| YDX Moro-specific kits | SpeedBox / VOLspeed | PW-X3 in Moro 05/07 | Same, model-tuned | |
| Ridewill rebrands | ridewill.com | — | Rebranded eplus | — |

**Install pattern (VOLspeed/SpeedBox class, PW-X3):**

```
1. Remove motor protection cover (T-screws on crankcase side).
2. Locate speed-sensor harness / motor-side connector.
3. Unplug OEM connector; insert tuning module inline.
4. Route module inside crankcase (eplus/MBIQ house it inside the motor cover).
5. Reassemble; re-fit cover.
6. Activate via display button sequence (VOLspeed) or app (SpeedBox 3.3B).
7. Set max speed (VOLspeed: up to 45; SpeedBox: 5 km/h steps).
```

**How they beat the limit:** the drive unit computes speed from motor-side data (rotor speed / final-drive / speed sensor). The module intercepts that source and reports a scaled-down value, so the firmware's compare against 25 km/h never fires at the true speed. Speed/ODO/avg then read proportionally wrong; SpeedBox specifically claims it does *not* falsify those (it likely operates on a different signal path than VOLspeed).

### 8.3 "Region spoof" and firmware patch (the non-device path)

No public Yamaha firmware-patch tool exists that is equivalent to Shimano's STUnlocker. If you want to change the firmware cut-off rather than spoof a signal, you must do it yourself:

1. **Dump the TMPM475 flash** (§7.1).
2. **Find the cut-off compare.** Search for floats `25.0` (`00 00 C8 41`), `45.0` (`00 00 34 42`), `32.19`, `24.0` in the assist-enable path.
3. **Find the region/config block.** Small enum compared against 0/1/2, or ASCII region strings.
4. **Patch** the constant or region byte.
5. **Fix checksums** in the image header and code CRC.
6. **Reflash** via SWD (simplest if you have the pads) or via the dealer-tool update channel if you can script it.

```python
import struct
img = bytearray(open("yamaha_pwx2.bin","rb").read())
for val,name in [(25.0,"EU"),(24.0,"JP"),(45.0,"S-pedelec")]:
    pat = struct.pack("<f", val)
    i = img.find(pat)
    if i >= 0:
        print(f"{name} {val} float at {hex(i)}")
```

Whether a single-constant patch is sufficient is unknown publicly — Yamaha firmware likely has several gating compares, as with Shimano. The *device* route avoids this uncertainty and is why the market is device-based.

### 8.4 Speed-sensor magnet trick (mechanical)

The classic: reduce the effective speed reported by moving the magnet or halving magnets per revolution. On Yamaha the speed is derived internally, so the magnet trick is firmware-dependent and generally less reliable than on Chinese hub systems. Test empirically; device route is the dependable one.

---

## 9. Throttle & power tuning

Yamaha PW motors are **pedal assist only** — no throttle input, assist gated on torque + cadence. A twist-grip requires synthesising torque, as with Shimano.

### 9.1 Tunable parameters

| Parameter | Official | Aftermarket | Effect |
|---|---|---|---|
| Assist levels (ECO+/ECO/STD/HIGH/EXPW) | Fixed in firmware | Some modules alter response | Power curve |
| Max assist speed | Region | VOLspeed/SpeedBox/eplus | §8 |
| Max torque | No | Rewind motor (thicker copper) `[avdweb]` | Higher permissible power; efficiency up |
| Start-up assist / tilt sensor (PW-ST) | Limited | — | Tilt sensor can matter on steep starts |
| Walk assist | Yes | — | Push mode |
| Motor current limit | No | Hardware: clamp via ACS723 path (avdweb suggests changing the ACS723 circuit) | Lower torque → protects nylon gear |

### 9.2 The nylon-gear failure is the tuning ceiling

`[COMMUNITY — avdweb]`: the PW-X2's **54t nylon gears break** under the motor's own maximum force — "definitely a design flaw." Out of warranty a Yamaha replacement is ~**$750**. avdweb sources replacement nylon gears. Over-tuning torque accelerates that failure.

This is the practical limit on "more power": the gear train, not the motor or controller, is the fuse. If you want torque headroom, lower the current limit (protects gears) rather than raise assist multipliers.

### 9.3 Throttle synthesis (research direction, not a product)

To add a throttle you would inject a torque-sensor signal at the BB board's output into the MCU. The MCU expects a strain-gauge conditioned voltage that varies with pedal force; a constant or throttle-mapped voltage will be accepted if there is no plausibility check, but most modern firmware correlates torque with cadence and speed and will fault or cut assist. The legacy link's "motor only checks the battery frame" simplicity does **not** extend to the torque path — that's internal to a sealed MCU and does the real work.

---

## 10. BMS & charger handshake — **the elimination core (this one is solved)**

This is the section with a working, inspectable, open-hardware solution. Yamaha's legacy 3-pin link is the reference design for battery authentication removal on e-bikes, precisely because the security model is "checksum + battery percent, nothing else."

### 10.1 The security model (restated because it's the whole game)

On the legacy 3-pin link:

1. **Battery sends** a 19-byte frame every ~250 ms over a single-wire open-collector line at 2400 8E1.
2. **Motor checks** exactly two things: the **checksum (B19)** and the **battery percentage (B5)**.
3. **Motor does not validate the battery cryptographically** — no challenge-response, no ID, no pairing, no encryption.
4. **If the motor doesn't get a valid frame within 2–4 s, it shuts off** and won't power the drive.
5. **The battery also won't supply power freely**: it starts in low-power, provides only VBat at tiny current to keep the motor in standby, and will trip to **AFE Fault** (often unrecoverable) if current is drawn when it hasn't been authorised.

So the two sides of "getting a third-party battery to work" are:
- **Battery side**: get the pack to enable its FETs (charge + discharge) — for a *genuine* pack you do this with the pack's own login/charger; for a *third-party* pack you don't use the OEM BMS at all.
- **Motor side**: present a valid 19-byte frame so the motor stays on — this is the emulator's job.

### 10.2 The emulator dongle — architecture

`[COMMUNITY — RECESSIM wiki; avdweb.nl; OSHW project gamerpaddy; open-battery.org]`

The dongle sits **between a third-party battery and the motor**, supplies power straight through, and synthesises the 19-byte frame:

```
   Third-party pack           Yamaha motor
   (any 24–48 V, ≤60 V max)      (PW-X etc.)
        B+ ──────────────────────────► B+ (motor sees pack voltage)
        B− ──────────────────────────► B− (common)
        DATA ◄──── dongle pulls low per bit ────── motor's 4.7k pull-up
                 │
        ┌────────┴─────────────────────────────────────────┐
        │  EMULATOR DONGLE                                  │
        │   • MCU: ATtiny85 (or ATmega328P)                 │
        │   • EXTERNAL TCXO  ← mandatory (timing strictness)│
        │   • Optocoupler to pull DATA low (isolation)      │
        │   • DC-DC from pack to 3.3/5 V                    │
        │   • LTC2944 coulomb counter (fuel gauge)          │
        │   • EEPROM for capacity persistence               │
        │   • 6-LED bar + optional NRF24L01 wattmeter       │
        │   • JP2 jumper = disable power-save (+12 mA)      │
        └───────────────────────────────────────────────────┘
```

**Design rules the source is emphatic about:**

1. **External TCXO is mandatory.** Internal RC drift with temperature breaks the timing and the motor drops it.
2. **Optocoupler for the DATA pull-down**, not a transistor, because it *isolates* the DC-DC — a DC-DC failure would otherwise dump 42 V onto the DATA pin and destroy a tiny dual-NPN in the motor. (Same hazard exists if you drop your keys across the battery contacts, since the big storage cap holds charge.)
3. **The dongle only pulls low** — it never drives a level; the motor's pull-up defines the idle-high. This suits the open-collector line.
4. **It turns on only when the motor is connected and on**, to save pack power (JP2 disables this).
5. **Capacity is coulomb-counted by LTC2944** and stored in EEPROM.

### 10.3 The emulator firmware — actual calibrated constants

`[COMMUNITY — RECESSIM; gamerpaddy OSHW; pastebin v1.5]`

```c
// ---- timing calibration (ATtiny85, TCXO) ----
#define SENDDELAY   198000   // delay between datasets; capture must be 164 ms
#define BITTIME     490      // bit duration; tune for 417 µs start bit in 0xFF
#define PARITYDELAY 0.97     // parity bit length modifier; capture must be 417 µs
#define BITDELAY    1.038    // bit length modifier; 0xFF first 2 bits = 3337 µs

// ---- default frame: 100% | 19.15 °C | 38 V | 400 Wh | 1024 mA ----
byte data[] = {
  0xFF, 0xFF, 0x0E, 0x06,  0x64,  0x19,  0x01, 0x7F, 0x02, 0xF8,
  0x2A, 0xF8, 0x01, 0x18, 0x11, 0xF0, 0x04, 0x00, 0x00
};

void setup() {
  pinMode(0, OUTPUT);          // TX (drives optocoupler -> pulls DATA low)
  analogReference(INTERNAL);
}

byte chksum() {
  int _t = data[0];
  for (byte i = 1; i < 18; i++) _t -= data[i];
  return _t & 0xFF;            // equivalent to the (x+256) byte formula
}
```

The repo notes the ATtiny85 core library lacks SoftSerial, so the author **bit-banged** the 2400 8E1 protocol with these calibrated timings. Version 4 added a TCXO and a programming header; V4.1 dropped a no-longer-needed jumper link.

**Hardware revisions (all OSHW-lab published):**

| Ver | Key change |
|---|---|
| 0.1 | Arduino + LM2596HV DC-DC + external 16-bit ADC (proved unnecessary later) |
| 1 | **Optocoupler** for safe DATA pull-down |
| 2 | Arduino Mini daughterboard, all components on it |
| 3 | ATtiny85, smaller, double-sided |
| 3.5 | Single-sided (cheap fab) |
| 4 / 4.1 | TCXO, programming header/jig, not as tightly packed; 4.1 drops jumper |

OSHW project pages: `https://oshwlab.com/gamerpaddy/yamaha-accu-dongle-v4` (and `-2`, `-3_copy`). Independent ATmega328PB project: `https://github.com/gregyedlik/Yamaha-BMS-companion`.

### 10.4 The commercial dongle (avdweb / avandalen)

`[COMMUNITY — avdweb.nl; Tindie; Elecrow]`

A more polished dongle built on the same protocol:

- Runs the motor on **any pack 24–48 V** (max 60 V).
- **LTC2944** coulomb-counting fuel gauge (accurate, not voltage-derived).
- 6-LED bar; optional **NRF24L01** for Bluetooth wattmeter.
- `JP2` jumper disables power-save (adds ~12 mA drain) so the dongle keeps counting while an off-bike battery is being charged.
- Reverse-polarity protection; DATA output short-circuit protection.
- Sold via **Tindie** (NL/BE/DE) and **Elecrow** (rest of world).
- **Does not work on CAN systems** (PW-X3, SyncDrive, S2).

**Known quirk:** Yamaha **PAS Babby** needs the dongle disconnected from the battery each time.

**Functional losses you accept:**
- OEM fuel gauge replaced by dongle coulomb counting.
- Dealer battery diagnostics voided (pack won't present as genuine).
- JP2 route adds ~12 mA parasitic drain.
- High-power preserved, up to ~**30 A**.

### 10.5 Step-by-step: eliminate the OEM BMS and charger handshake

**Goal:** run a Yamaha PW-X/PW-X2/PW-ST/PW-SE/PW-TE/PW-CE motor on a third-party pack, charging with any CC/CV supply.

```
HARDWARE
  □ Emulator dongle (V4.1 OSHW or avdweb commercial)
  □ Third-party pack, 24–48 V nominal (max 60 V), 10S Li-ion or LiFePO4
  □ Motor-side battery connector (match Yamaha 3-pin; JST JWPF family on PW-SE era)
  □ CC/CV charger sized to the pack (not the OEM charger)

WIRING (legacy 3-pin systems only — NOT PW-X3 / S2 / SyncDrive CAN)
  1. Pack B+ → dongle B+ → motor B+
  2. Pack B− → dongle B− → motor B−
  3. Motor DATA → dongle DATA (optocoupler pull-down output); do NOT connect pack to DATA
  4. Dongle power: from pack through its DC-DC; observe reverse-polarity protection

BRING-UP
  5. First test WITHOUT the motor: connect dongle to a 36 V supply and pull DATA to 5 V via ~2200 Ω
     (avdweb functional test). Verify 19-byte frame at 2400 8E1 on a scope / Logic 2.
     Decode config: 2400 baud, 8 data, even parity, 1 stop, LSB first, non-inverted.
  6. Verify bit timing: 0xFF start bit ≈ 417 µs; 0xFF first two bits ≈ 3337 µs; frame period ≈ 250 ms.
  7. Connect to the motor; power on; motor should wake and accept power within 2–4 s.
  8. Load test gently; monitor motor current; confirm no motor cutoff (frame cadence stable).
  9. If motor drops after a few seconds → timing drift (check TCXO) or checksum wrong (recompute).

CHARGING WITH ANY SUPPLY
 10. Charge off-bike with a CC/CV supply at pack max (e.g. 42.0 V for 10S) ≤ rated current.
     If dongle is between pack and no motor, enable JP2 so it keeps counting (adds ~12 mA).
 11. If JP2 left open, capacity display only corrects at full charge (voltage cutoff → 100%).
```

### 10.6 Why this works when Shimano doesn't

| | Yamaha legacy | Shimano 1st-gen |
|---|---|---|
| Which side validates | **Motor validates the battery** | **Battery validates the motor/charger** |
| What's checked | checksum + battery % only | 0x30 17-byte challenge / 18-byte response, replay accepted |
| Emulator target | **the battery** (synthesise 19-byte frame) → solved, open HW | **the motor or the charger**; no public motor-side pack impersonator |
| Result | Third-party pack **runs the bike** | Third-party pack can **charge/discharge on bench** but not run the motor |

This is the key insight: on Shimano the authentication is on the *wrong side* for a cheap emulator, because the motor is a closed black box that won't accept a non-genuine pack, and the charger side only governs charging. On Yamaha the motor's check is a two-field sanity test, so a $5 MCU can satisfy it.

### 10.7 CAN era (PW-X3 / S2 / SyncDrive) — not solved

- 5-pin CAN battery interface; no public byte-level frame map.
- open-battery.org: "CAN systems… cannot be emulated and substitution is off the table."
- Best public starting point: `bobmorane83/Giant-CanBus` (Python, 2019 Giant Trance E+1 Pro captures) for the SyncDrive CAN side.
- **Do not attempt to feed a 3-pin dongle to a PW-X3** — different electrical interface and protocol; no effect or a fault.

### 10.8 Charger ecosystem (OEM)

`[COMMUNITY-shop — open-battery.org service tools]`

| Charger | IDs | Output | Packs |
|---|---|---|---|
| **PASC9** | X1R-8210C-10, X1R-82107-10-00, T2400820A; EAN 4260360833076 | **42 V DC 4 A**, 220–240 V in | PASB6 InTube-era (2019+) |
| **PASC11** | PASC11 | 100–240 V wide input | Alternative |
| PASC10 / PASC12 | — | — | PASB4 / PASB5 (**not** interchangeable with PASB6) |

**Charge-socket repair** (very common fault): Yamaha does not sell the socket separately; shops replace it as a pair with a sturdier metal 4-pin connector (**PWT-YMH4F**, grease **PWT-YMH4FG**, sets **PWT-YMH-SET/G-SET**, kit **PWT-YMH-REPAIR**). Consequence: that pack then charges **only with its repaired charger**. So "third-party charger support" and "socket repair" interact — a repaired socket locks out stock chargers.

**Er71** is a comms-interface fault (not a brick): dealer bulletin shims behind the battery connector (4× **T8** Torx), keep lock play under 3 mm; dielectric grease as supplement. Clear stored E71 via the display routine (§4.2). A named shop rebuilds the comms unit and adds a self-reset board (its "Freischaltelektronik") — confirming Er71 is engineerable-out.

---

## 11. Third-party battery support — final assessment

| Case | Feasible? | Route |
|---|---|---|
| Legacy 3-pin (PW-X, X2, ST, SE, TE, CE), **any pack 24–48 V** | **Yes, working, open HW** | Emulator dongle (§10.2–10.5) |
| Legacy 3-pin, pack with its own BMS (any generic) | **Yes** | Dongle supplies the frame; pack BMS does protection |
| **CAN (PW-X3, S2, PW-XM, SyncDrive)** | **No (public)** | research-open (§10.7) |
| Recelling PASB6 with new cells | **Yes** | Physical cycle to recalibrate (software can't); §12 |
| OEM pack with non-OEM charger | **Yes** | CC/CV supply at pack max voltage/rated A |
| Japanese **PAS Babby** | Partial | Disconnect dongle from battery each time |

**Build notes for a DIY pack:**
- 10S (36 V nominal, 42 V max CC/CV) is the natural fit; the dongle supports up to 48 V nominal, 60 V absolute.
- Use a pack BMS with **real over-voltage/over-current/temperature protection** — you are removing the OEM BMS, so the third-party BMS is now load-bearing for safety.
- Coulomb counting in the dongle means displayed capacity tracks the new pack, not the OEM's.
- Do not exceed **30 A** continuous in the high-power path.

---

## 12. Third-party charger support — final assessment

- **Feasible**: any CC/CV charger at pack max voltage (42.0 V for 10S), ≤ pack rated current, for both legacy and CAN bikes *of the same brand pack type*. The charger's handshake is only an issue if you're using a *third-party* charger on an *OEM* pack.
- **OEM pack + third-party charger**: possible only after the pack's own handshake (charger polls, pack authorises). A dumb supply connected to a genuine PASB6 gets no FET enable.
- **Third-party pack + third-party charger**: trivially works — the third-party BMS governs charging; the Yamaha system never sees this if the pack is charged off-bike.
- **Charge socket repair** locks the pack to its own repaired charger (§10.8). Plan for that before cutting the socket.

---

## 13. Install & use manual

### 13.1 Yamaha e-Bike Diagnostic Software

```
1. Install the Yamaha diagnostic software (free, Windows; dealer-distributed).
2. Connect a **USB micro-B** cable to the display's service port (36 V PW systems).
3. Enter PC mode on the display: hold ASSIST-DOWN + POWER > 2 s → "Pc" / "USB PC CONN".
4. Open software; it enumerates drive unit.
5. Read: fault codes + freeze-frame; battery residual capacity + charge cycles (if readable).
   (No SoH/deterioration; no reset/pair; often no battery read on Simplo/Trendpower/PW-X3.)
```

### 13.2 Error-log clear (no PC)

```
Power on → hold POWER until "d" → mode 3 (arrows) → hold DOWN ~2 s → error log
→ LIGHT + UP/DOWN together until "E0".
```

### 13.3 Emulator dongle install (legacy only)

See §10.5. Summary: pack B+/B− straight through, DATA from dongle to motor, external TCXO, optocoupler, bench-verify 2400 8E1 frame before connecting motor.

### 13.4 Derestriction module (PW-X3 example)

```
1. Remove motor protection cover (crankcase T-screws side).
2. Unplug speed-sensor / motor-side connector.
3. Insert module inline (VOLspeed/SpeedBox/eplus/MBIQ).
4. Route inside crankcase; refit cover.
5. Activate via display buttons or app; set max speed (VOLspeed up to 45; SpeedBox 5 km/h steps).
```

---

## 14. Tools & software — master list

| Tool | Type | Use | Source |
|---|---|---|---|
| **Yamaha e-Bike Diagnostic Software** | Free PC SW | Faults, battery residual/cycles | Dealer-distributed; manual at device.report / manuals.plus |
| **DU-08xx Service Manual** | PDF | Wiring, 2-pin display diagram | `raymon-bicycles.com/.../143_my2023_yamha_eng_sm.pdf` |
| **RECESSIM Yamaha dongle wiki** | Docs | Full frame map + dongle history | `https://wiki.recessim.com/view/Yamaha_EBike_Battery_Dongle` |
| **gamerpaddy Yamaha dongle (OSHW)** | HW/SW | Emulator V0.1→V4.1 + Arduino/ATtiny code | `https://oshwlab.com/gamerpaddy/yamaha-accu-dongle-v4` (+`-2`, `-3_copy`) |
| **avdweb Yamaha dongle** | HW | Commercial dongle, LTC2944 gauge, NRF24L01 | `https://www.avdweb.nl/solar-bike/batteries/battery-hack`; Tindie; Elecrow |
| **gregyedlik/Yamaha-BMS-companion** | HW/SW | ATMEGA328PB emulator project | `https://github.com/gregyedlik/Yamaha-BMS-companion` |
| **bobmorane83/Giant-CanBus** | SW | CAN RE for Giant SyncDrive (Yamaha) | `https://github.com/bobmorane83/Giant-CanBus` |
| **pedelecforum.de thread 39480** | Docs | Original Yamaha RE (byte 16, checksum, charge port pinout) | `https://pedelecforum.de/forum/index.php?threads/yamaha-reverse-engineering.39480/` |
| **OpenBattery Yamaha (PASB6)** | Docs | Architecture, auth, service tools, repair | `https://open-battery.org/docs/yamaha/pasb6-multi-location-intube/` |
| **VOLspeed V3/V4** | HW | Speed derestrictor, up to 45 km/h | volspeed.de |
| **SpeedBox 3.3 / 3.3B / 3.1** | HW | Bus spoof, app-configurable | speedbox-tuning.com |
| **eplus Advanced Tuning** | HW | Hidden crankcase module, PW-X3/S2/etc. | eplus.bike |
| **MBIQ-P** | HW | PW-X3 + SyncDrive 2 Pro module | Markus Bender (manual PDF) |
| **sIMPLEk** | HW | Signal scaling | simplek.de |
| **LTC2944** | IC | Coulomb-counting fuel gauge | `analog.com/.../2944fa.pdf` |
| **TMPM475FYFG** | MCU | PW-X2 motor MCU (Cortex-M, 256 KB) | Toshiba |
| **J-Link / ST-Link / OpenOCD** | HW/SW | SWD dump of motor MCU | — |
| **Ghidra / IDA / Cutter** | SW | Static analysis (Cortex-M, base 0x0) | — |
| **Saleae Logic / MSO** | HW | Capture 3-pin UART (2400 8E1) | — |

---

## 15. ASCII diagrams

### 15.1 Legacy 3-pin emulator in situ

```
   ┌───────────────┐        ┌──────────────────┐        ┌──────────────────┐
   │ Third-party   │  B+    │   EMULATOR       │  B+    │  Yamaha motor    │
   │ pack 24–48 V  │───────►│   DONGLE         │───────►│  PW-X / X2 / ST  │
   │ (max 60 V)    │  B−    │  ATtiny85+TCXO   │  B−    │  TMPM475FYFG     │
   │ own BMS       │◄──────►│  opto◄─DATA◄─────│◄───────│  4.7kΩ pull-up   │
   └───────────────┘        │  LTC2944 gauge   │  DATA  │  (idle high 5 V) │
            ▲               └──────────────────┘        └──────────────────┘
            │                        │ synthesises
            │                        │ 19-byte frame @ 2400 8E1, 250 ms
     CC/CV charger                   ▼
     (pack max, e.g. 42.0 V)   motor checks: B19 checksum + B5 percent
                               → if valid: assist enabled
                               → if invalid for 2–4 s: motor shuts off
```

### 15.2 19-byte frame on the wire (time domain)

```
  bit:  ┌─start─┐ D0 D1 D2 D3 D4 D5 D6 D7 P(even) ┌stop─┐   next byte...
 idle │         └──┴──┴──┴──┴──┴──┴──┴──┴──┴───────┴       idl
 5 V  ─┐                                                    ┌─
       └── pull low 417 µs per bit (LSB first, non-inverted)

  one byte every ~3.33 ms (8E1 @ 2400 ≈ 4.58 ms incl. parity/stop at line rate;
  calibrated bit tuning in dongle targets the measured 417 µs / 3337 µs anchors)

  19 bytes per dataset; datasets ~250 ms apart (capture shows 164 ms)
```

### 15.3 CAN path (PW-X3 / SyncDrive) — the unsolved boundary

```
   ┌───────────┐  5-pin: + − CANH CANL (sig)   ┌──────────────────┐
   │  Battery  │◄──────────────────────────────►│ Yamaha PW-X3     │
   │  CAN BMS  │                                 │ (converts CAN →  │
   └───────────┘                                 │  internal frame) │
                                                 └────────┬─────────┘
                                                          │ CAN
                                                          ▼
                                                 ┌──────────────────┐
                                                 │ Display C /      │
                                                 │ Interface X      │
                                                 └──────────────────┘

   3-pin dongle  ✗  does NOT work here
   public byte map ✗  not available
   best start: bobmorane83/Giant-CanBus (Python captures)
```

### 15.4 Motor MCU debug (Cortex-M, known)

```
   ┌──────── TMPM475FYFG (256 KB flash) ────────┐
   │                                             │
   │  ● SWDIO     ● SWCLK                       │  1.27 mm pitch cluster
   │  ● GND       ● nRESET                      │
   │                                             │
   │  → J-Link / ST-Link → OpenOCD dump 0x0..0x40000
   │  → Ghidra: ARM:LE:32:Cortex
   └─────────────────────────────────────────────┘
```

---

## 16. References

**OEM / primary**
- Yamaha PW-X3 spec (EU): `https://global.yamaha-motor.com/business/e-bike-systems/products36/pw-x3/spec.html`
- Yamaha battery & charger lineup (PASB6 625, PASC9): `https://global.yamaha-motor.com/business/e-bike-systems/products/battery-charger`
- Yamaha 36 V battery & charger lineup: `https://global.yamaha-motor.com/business/e-bike-systems/products36/battery-charger`
- Yamaha Service Manual DU-08xx (PW-X2, X2 45, TE/ST, CE, X3, S2, Interface X): `https://www.raymon-bicycles.com/userdata/filegallery/original/143_my2023_yamha_eng_sm.pdf`
- Yamaha diagnostic software guide (device.report): `https://device.report/manuals/yamaha-e-bike-diagnostic-software-guide`

**Community reverse-engineering / emulators**
- RECESSIM, Yamaha EBike Battery Dongle (frame map, checksum, dongle history): `https://wiki.recessim.com/view/Yamaha_EBike_Battery_Dongle`
- avdweb, Yamaha/Giant mid-drive dongle for 3rd-party batteries: `https://avdweb.nl/solar-bike/batteries/battery-hack`
- avdweb, Yamaha PW-X2 mid-drive tear down (MCU, MOSFETs, gate driver, gears): `https://avdweb.nl/solar-bike/hub-motor/yamaha-pw-sx2`
- OSHW gamerpaddy, Yamaha accu dongle V4: `https://oshwlab.com/gamerpaddy/yamaha-accu-dongle-v4`
- OSHW gamerpaddy, dongle V2: `https://oshwlab.com/gamerpaddy/yamaha-accu-dongle-2`
- OSHW gamerpaddy, dongle V3.5: `https://oshwlab.com/gamerpaddy/yamaha-accu-dongle-3_copy`
- Dongle V1.5 Arduino code: `https://pastebin.com/raw/FQjhjRMy`
- gregyedlik, Yamaha-BMS-companion (ATMEGA328PB): `https://github.com/gregyedlik/Yamaha-BMS-companion`
- bobmorane83, Giant-CanBus (Python): `https://github.com/bobmorane83/Giant-CanBus`
- pedelecforum.de, Yamaha reverse engineering: `https://www.pedelecforum.de/forum/index.php?threads/yamaha-reverse-engineering.39480/`
- pedelecforum.de, Selbstbau-Akku für Yamaha (DIY pack range extender, 600 Wh): `https://www.pedelecforum.de/forum/index.php?threads/selbstbau-akku-fuer-yamaha-haibike-mit-600wh.41701/`
- OpenBattery Yamaha PASB6 (architecture, auth, service tools, component repair): `https://open-battery.org/docs/yamaha/pasb6-multi-location-intube/`
- OpenBattery Yamaha authentication: `https://open-battery.org/docs/yamaha/pasb6-multi-location-intube/authentication/`
- Liofit, Er71 fault repair: `https://www.liofit.com/fehlercode-er71-yamaha-e-bike-akku/`
- LTC2944 datasheet: `https://www.analog.com/media/en/technical-documentation/data-sheets/2944fa.pdf`

**Forums / teardowns / retail**
- EMTB Forums, "Video time for the Yamaha motor… hacking it": `https://emtbforums.com/threads/video-time-for-the-yamaha-motor-hacking-it.36810/`
- EMTB Forums, Giant/Yamaha PW-X3 tuning: `https://emtbforums.com/threads/giant-yamaha-pw-x3-tuning.27394/`
- EMTB Forums, Yamaha diagnostic software Ver.2: `https://www.emtbforums.com/threads/yamaha-e-bike-diagnostic-software-ver-2.23857/`
- EMTB Forums, Error 71 PW-X2: `https://www.emtbforums.com/threads/error-code-71-pw-x2-motor-all-mountain-7.28089/`
- Electric Bike Review, Yamaha PW wiring / 3rd wire: `https://forums.electricbikereview.com/threads/yamaha-pw-series-electric-motor-wiring-diagram-for-a-2017-giant-explore-e-2.48992/`
- Electric Bike Review, Haibike/Yamaha error 71: `https://forums.electricbikereview.com/threads/haibike-yamaha-error-code-71.41514/`
- Endless Sphere, Yamaha hacking dongle for 3rd-party batteries: `https://endless-sphere.com/sphere/threads/yamaha-hacking-dongle-to-use-3rd-party-batteries.114108/`
- VOLspeed, Yamaha PW-ST tuning: `https://blog.volspeed.de/yamaha-pw-st-tuning-442/?lang=en`
- ebiketuner, "How to derestrict an eBike with a Yamaha motor": `https://ebiketuner.com/blogs/news/how-to-derestrict-an-ebike-with-a-yamaha-motor`
- eplus, Yamaha PW-X3 Advanced Tuning: `https://eplus.bike/en/prodotto/yamaha-pw-x3-advanced-tuning/`
- eplus, Yamaha PW-X/X2/SE/TE/ST tuning: `https://eplus.bike/en/prodotto/yamaha-pw-x-se-te-st-chip`
- e-bikepower, Speedbox 3.3 for Yamaha: `https://e-bikepower.eu/product/speedbox-3-3-for-yamaha`
- ridewill, eplus Racing Speed Unlocker PW-X3: `https://ridewill.com/p/en/eplus-yam-pwx3-racing-speed-unlocker-advanced-release-kit-for-yamaha-pw-x3-engines/1487120`
- MBIQ-P operating instructions (PW-X3 / SyncDrive 2 Pro): `https://yeollin.info/files/BA-MBIQ_PW-X3_SD2P_en.pdf`
- Tindie, Yamaha battery dongle: `https://www.tindie.com/products/avandalen/yamaha-battery-dongle/`
- Elecrow, Yamaha mid-drive motor dongle: `https://www.elecrow.com/yamaha-mid-drive-motor-dongle-to-use-3rd-party-batteries.html`
- eBike24, Yamaha charging-port cable: `https://www.ebike24.com/yamaha-charging-port-cable-intube-battery`

---

*See companion note: [[02-Analysis/Notes/Shimano]] — same structure. The contrast in §10.6 (which side validates) is the most important cross-document finding: Yamaha's legacy link is the open reference design for handshake elimination, Shimano's is a closed wall.*
