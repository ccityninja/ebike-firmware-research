---
tags: [analysis, shimano, steps, e-tube, di2, can, uart, bms, charger-handshake, speed-unlock, derestriction]
vendor: Shimano
system: STEPS / E-TUBE / Di2
date_created: "2026-11-28"
status: research-complete
confidence: mixed (OEM-documented where cited to si.shimano.com; community-sourced where cited to forum/RE repos)
related:
  - "[[02-Analysis/Notes/Yamaha]]"
  - "[[00-Meta/Templates/Firmware Analysis]]"
  - "[[00-Meta/MOCs/Patches]]"
  - "[[00-Meta/MOCs/Tools Index]]"
---

# Shimano STEPS — Firmware / Hardware / Bus Protocol Research

> **⭐ TL;DR (plain English):** This note collects everything publicly known about how Shimano STEPS e-bike systems are built and how their parts (display, motor, battery, charger) talk to each other. Shimano keeps its internal messages (the byte-level "protocol") secret — the only detailed public knowledge comes from hobbyists who reverse-engineered the older, first-generation batteries, which use a simple two-wire serial link (UART). On those older batteries the charger-and-battery "handshake" is fully mapped and there is no per-bike pairing, but the harder part — getting a non-Shimano battery to run the bike — is **not publicly solved**; what the motor itself checks is unknown. Newer systems moved to a different bus (CAN) and a higher-voltage signalling scheme (E-TUBE), and you must not assume the old documented behaviour carries over. In short: some things are known and documented, some are community-guessed, and the key motor-side gap is openly admitted as unsolved.

> **Scope note.** This document consolidates the public technical record on Shimano STEPS drive systems: hardware, bus topology, the E-TUBE link layer, the battery↔charger↔motor UART handshake, and the derestriction ecosystem. Everything below is sourced. Where a claim is OEM-documented it is cited to `si.shimano.com` (Shimano's own technical portal). Where it is community reverse-engineering it is cited to the specific GitHub repo / forum thread, and is flagged `[COMMUNITY]`. **The community record is the only public source for the byte-level protocol** — Shimano does not publish it.

---

## 1. Overview — product lines and what each contains

Shimano's e-bike stack is organised as **Drive Unit (DU-)** + **Battery (BT-)** + **Display / Cycle Computer (SC-)** + **Switch (SW-)** + **optional Di2 derailleur (RD-)** + **mount/BMS (BM-)** + **charger (EC-)**. All of it sits on one shared bus: **E-TUBE**.

| Generation | Drive units | Battery (BT-) | Display | Notes |
|---|---|---|---|---|
| STEPS 1st gen (2014-2016) | DU-E6000 / E6001 / E6002 / E6010 / E6012 | BT-E6000 / BT-E6010 / BT-E6001 | SC-E6000 / SC-E6010 | 2-wire UART to battery, 8E1-ish; 10S4P 418 Wh standard |
| STEPS MTB era (2017-2019) | DU-E7000, DU-E8000, DU-E8080 | BT-E8010 (504 Wh), BT-E8020 | SC-E7000, SC-E8000 | eMTB mode introduced; DU-E8000 = 70 Nm; CAN on internal bus |
| EP era (2020-2022) | DU-EP800, DU-EP800-CRG, DU-E6100, DU-E5000 | BT-E8035, BT-E8035-L (630 Wh), BT-EN8xx | SC-EM800, SC-E6100 | EP8 = 85 Nm; EW-SD300 mini connector era |
| EP801 / C2 era (2022+) | DU-EP801, DU-EP801-CRG, DU-EP600, DU-EP600-CRG, DU-EP500 | BT-EN805 (630 Wh), BT-EN806, BT-EN8xx | SC-EM800, SC-EN600, SC-EN500 | 3D-printable battery connector publicly documented (CapnDeCode) |

Model-number conventions worth internalising (`[COMMUNITY]`, open-battery.org glossary):

- `BT-E60xx` → City/Trekking, 60-series pack. `BT-E80xx` → eMTB/E8000/EP8 era.
- `-L` suffix → longer cell-count variant (e.g. BT-E8035-L = 630 Wh).
- `-A` suffix → **Japan derate**. Japanese-market packs ship with reduced capacity: BT-E8010-A / BT-E8035-A / BT-E8035-L-A run 13 Ah / 468 Wh; BT-E8016-A / BT-E8036-A run 16.2 Ah / 583 Wh. Rest-of-world values apply otherwise.
- `-CRG` drive unit suffix → cargo-bike variant.

**Di2 integration.** Di2 is *not* a separate system on STEPS bikes — it rides the same E-TUBE bus. A STEPS drive unit exposes E-TUBE ports to which the Di2 derailleur/front derailleur/shifters connect. For cross-brand setups there is an official **CAN adapter** (DM-EX0004, `TL-CA100`) that "connects the SHIMANO Di2 gear shifting system to an assist bicycle with a drive unit from another company" — i.e. Shimano explicitly bridges its shifting bus to a foreign motor's CAN. That adapter is a useful documented boundary between E-TUBE-proper and plain CAN.

---

## 2. Module communications topology

Two *distinct* electrical domains exist on a STEPS bike and conflating them is the single most common reverse-engineering error:

```
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │                         DOMAIN A — E-TUBE 2-wire (all control modules)        │
 │                                                                              │
 │   SW-EM800-L        SC-EM800 / SC-E7000        RD-M8050 (Di2)                  │
 │     │                    │                        │                           │
 │     └──── EW-SD300 ──────┼──── EW-SD300 ─────────┘                           │
 │                          │                                                   │
 │                    [ junction / ports ]                                       │
 │                          │                                                   │
 │                 ┌────────┴─────────┐                                         │
 │                 │  DU-EP801 DU      │  ← drive unit = E-TUBE master          │
 │                 │  (4× E-TUBE ports)│                                        │
 │                 └────────┬─────────┘                                         │
 │                          │                                                   │
 │        ┌─────────────────┴──────────────────┐                               │
 │        │                                    │                               │
 │   ┌────┴─────┐  HIGH-POWER + UART     ┌─────┴──────┐                        │
 │   │ BT-EN805 │◄───────────────────────►│  motor     │                        │
 │   │ battery  │  (see §3/§10)           │  phase+PWM │                        │
 │   └──────────┘                         └────────────┘                        │
 │                                                                              │
 └─────────────────────────────────────────────────────────────────────────────┘

 ┌─────────────────────────────────────────────────────────────────────────────┐
 │              DOMAIN B — plain CAN (speed sensor, accessories, TL-CA100)      │
 │                                                                              │
 │   TL-CA100 CAN adapter ─── CAN H/L ─── foreign drive unit / speed sensor      │
 │   SM-PCE02 ─── USB ─── PC (E-TUBE PROJECT Professional V5)                   │
 │                                                                              │
 └─────────────────────────────────────────────────────────────────────────────┘
```

From the Shimano dealer manual (DM-DUE001, EP8/EP6/EP5):

> "Connect the speed sensor's electric wire to the drive unit's terminal block. Connect the electric wires to the drive unit's E-TUBE ports. **Be sure to attach dummy plugs to any unused E-TUBE ports.**"
> "CAN cable / CAN port TL-CA100"

Key topological facts:

1. **Drive unit is the E-TUBE bus master and power source.** Low-power modules (shifters, derailleurs, display, switches) are *powered over the same two wires that carry comms*. The drive unit supplies that rail.
2. **Battery is on a separate high-power connector**, not an E-TUBE SD300 port. Its communication is either UART (1st-gen) or CAN (EP8-era) multiplexed into the battery connector (see §10).
3. **Two accessory power outputs on DU-EP801**: both `12 V @ 2 A`; one labelled `ACC` (always on while bike on), one `LIGHT` (switched by E-TUBE switch or display). This is a documented, benign power tap `[COMMUNITY — Chrismettal]`.
4. **Speed sensor** on a dedicated terminal block on the drive unit — this is the derestriction attack surface `[see §8]`.
5. **Unused E-TUBE ports need dummy plugs** — an open port changes bus termination/impedance; this matters when you insert a sniffer.

---

## 3. Bus protocols

### 3.1 Physical layer — E-TUBE over EW-SD300 / EW-SD50

`[COMMUNITY — Chrismettal/Shimano-E-Tube, scope captures]`

| Property | Value |
|---|---|
| Wires | **2-wire** (red + black conductor inside EW-SD300 jacket) |
| Connector | EW-SD300 = 3.45 mm (EP8 era); EW-SD50 = 5.1 mm (1st gen). Adapter **EW-AD305** bridges SD300↔SD50 |
| Power | Carried on the *same pair* as data |
| DC level, bike ON | ≈ **8.5 V DC** on the pair |
| DC level, bike OFF | ≈ **7.5 V DC** |
| Modulation | **BPSK**, ≈ **1 V peak-to-peak** riding on top of the DC |
| Carrier (EP8/EP800 bus) | **1 MHz** `[COMMUNITY — palosaari/epike_bus_dump]` |
| Idle cadence | ~**one 500 ms burst every 1000 ms** |
| When buttons pressed | Comms become near-continuous |
| Payload semantics | Believed to be **CAN telegrams** wrapped/modulated onto the 2-wire link |

Why 1 MHz matters operationally: `epike_bus_dump` states the carrier "is relatively high, and sampling it properly requires an ADC capable of 3–4 MSps… found in oscilloscopes and SDR receivers." A cheap USB logic analyser (24 MHz digital, no analog front end) cannot see it — you need either an MSO or an SDR path.

### 3.2 Sniffing the E-TUBE bus — concrete recipe

From `palosaari/epike_bus_dump` README (`https://github.com/palosaari/epike_bus_dump`):

> "Buy a Shimano EW-SD300 cable, cut it in half. The cable has a red and black conductor. Use a small series capacitor on the red conductor to block DC if the receiver does not have one (DC/AC coupling). The size of the capacitor is not critical, for example, **100nF** works well."

```bash
# 1. Tap: EW-SD300 cable, cut, series 100 nF on RED conductor (AC-couple out the ~8.5 V DC)
#    Attach at any free port — display rear ports are easiest.

# 2. Capture with an SDR (RTL-SDR works if the bus carrier is detectable)
#    Output must be 5 MSps unsigned byte for epike_bus_dump.
rtl_sdr -f 0 -s 3200000 -D - \
  | sox -r 3200000 -t raw -e unsigned -b 8 -c 2 - \
        -r 5000000 -t raw -e unsigned -b 8 -c 1 - remix 1 \
  | ./epike_bus_dump.py

# 3. Or from a scope capture (MSO5000 series):
./mso5000.py | ./epike_bus_dump.py

# 4. Or replay a stored capture:
cat ep800_poweron_sniff.bin | ./epike_bus_dump.py
```

Decoder output (real example from the repo) proves the bus carries CAN IDs with decodable fields:

```
[decod] ID 1a | speed: 11.4 km/h
[decod] ID 0d | assist mode: 0 (0=off, 1=eco, 2=trail, 3=boost)
[decod] ID 1a | walk mode: 1 (0=off, 1=on, 2=active)
[decod] ID 0d | max speed: 32.0 km/h
[decod] ID 0d | cadence: 58 rpm
[decod] ID 0d | battery: 60 %
[decod] ID 1a | ODO (total distance): 3813610 m
[decod] ID 26 | switch upper pressed
[decod] ID 3f | CRC OK | ce 3f 81 8a 4a 00 19 d7 ...
```

**Frame IDs observed on the EP800 bus:**

| CAN ID | Carries |
|---|---|
| `0x0d` | assist mode, max speed, avg speed, cadence, battery %, trip time |
| `0x1a` | speed, walk mode, ODO, DST, datetime, range (boost/trail/eco km) |
| `0x26` | switch events (upper/lower press, hold, release) |
| `0x3f` | multi-frame / compound telemetry, carries CRC (CRC OK in decoder) |

> **Note on "max speed 32.0 km/h"** — that is the *recorded* max, not a limit register. Do not read it as a config byte.

### 3.3 CAN framing seen in `epike_bus_dump` raw output

```
ce 3f 81 4c 33 25 ff 07 | CRC OK | LF | 12 | 0
^^ ^^ ^^ ^^ ^^ ^^ ^^ ^^
|  |  |  payload...          ← last bytes carry a CRC (CRC OK / CRC FAIL verdict)
|  |  frame index / sequence
|  +-- CAN ID (0x3f)
+----- preamble / length nibble
```

`3f 81` then 6 payload bytes. Multiple single-frame 8-byte messages make up the multi-frame telemetry on ID `0x3f`.

### 3.4 The legacy UART (1st-gen batteries — where the byte-level protocol is actually documented)

The only *fully* documented Shimano protocol in the public record is the **1st-gen battery UART**, not E-TUBE-CAN. Detail in §10. Summary:

| Property | Value |
|---|---|
| Physical | **2-wire UART**, separate TX/RX, 3.3 V logic |
| Baud | **9600**, 8N1 |
| Framing | Prefix, header, length, payload, **CRC** (`CRC-16/X-25` family) |
| Roles | Charger = comparably dumb supply that *polls*; battery = smart side holding charging state logic |
| Auth | **Command 0x30**, 17-byte challenge / 18-byte response |

---

## 4. Firmware — how Shimano firmware is distributed, locked, and updated

### 4.1 Distribution channels

| Channel | What it does | Access |
|---|---|---|
| **E-TUBE PROJECT for Mobile** (iOS/Android) | Consumer firmware update over Bluetooth (display bridges BLE↔E-TUBE), settings, e-TUBE RIDE | Free app store |
| **E-TUBE PROJECT for Windows** (Cyclist / Professional) | Full firmware update + component config + diagnostics, requires PC-linkage device for the deep functions | Free download from bike.shimano.com; **SM-PCE02 required for Professional V5** |
| **Shimano Service Center** | Dealer-only component replacement/updates | Dealer |

Official download page (cited in Chrismettal's repo): `https://bike.shimano.com/de-DE/e-tube/project/forwindows.html`

**Crucial structural point:** the firmware ships *inside the PC/mobile app installer*, not as per-device binary blobs on a public server. Updating a DU-EP800 means: app enumerates components over E-TUBE → knows the correct firmware for `DU-EP800` → pushes image → component flash-writes. There is no official "pick your firmware version" endpoint. **Downgrade is the hard step** (see §4.3).

### 4.2 Locked vs updatable

| Component | Updatable via E-TUBE PROJECT? | Notes |
|---|---|---|
| Drive Unit (DU-*) | **Yes** | Includes assist algorithm changes. Shimano does **not** publish changelogs; community observes assist-feel and torque changes across versions (e.g. E8000/EP8 "torque feel" revisions). |
| Display (SC-*) | Yes | |
| Battery BMS (BT-*) | **Yes — and this is the important one** | Battery firmware update is possible over E-TUBE. It changes nothing that helps you bypass auth (see §10). |
| Di2 derailleur | Yes (Di2 firmware is *separate* from STEPS firmware but same app) | |
| Switch / satellite | Yes | |

**What you cannot do through E-TUBE, even as a dealer:**

- Read per-cell voltages from the pack (pack-level only: cycle count, health %, error log, firmware version, leakage check)
- Reset or recalibrate the BMS
- Disable battery authentication
- Change the speed limit outside the region-defined table (see §8)
- Enable non-Shimano batteries

This is confirmed by open-battery.org's service-tools page, which states the V5 dealer tool "exposes no per-cell data and no reset or recalibration".

### 4.3 Getting firmware images for static analysis

Because images aren't published, extraction is normally done **from the device or from the app installer**. Three viable routes:

**(a) Intercept the app→device push.** With a BLE sniffer between phone and SC display, or a tap on the E-TUBE wire during update, capture the OTA transfer. The device announces component ID + current version, the app then streams the image. Capture = image + metadata.

**(b) Extract from the Windows installer.** E-TUBE PROJECT for Windows is a bundled package. Enumerate it:

```powershell
# Windows: find the embedded firmware blobs in the E-TUBE PROJECT install tree
Get-ChildItem "C:\Program Files*\SHIMANO\E-TUBE*\*" -Recurse -File |
  Where-Object { $_.Extension -in '.bin','.hex','.srec','.fw','.dat','.img' -or $_.Length -gt 100kb } |
  Select-Object FullName, Length | Sort-Object Length -Descending
```

Typical targets are component-specific containers keyed by product code (`DUEP800`, `BTEN805`, etc.). They are usually *not* raw Intel HEX — expect a wrapper with header (product code + version) followed by the image.

**(c) Dump the flash directly (most reliable for analysis).** Requires physical access to the drive-unit PCB and a debug interface (§7).

### 4.4 Downgrade / version pinning

The community-observed fact: users who *prefer* an older assist tune (e.g. pre-"torque reduction" E8000 firmware) want to roll back, and E-TUBE PROJECT refuses to flash older-than-current. Workarounds people use:

1. **Freeze auto-update**: don't run the app in update-triggering mode; keep an old app version installed offline.
2. **Intercept-and-swap**: capture a valid update session for the target component, then replay that same session against a device that was *not* updated (works only if the device's bootloader doesn't verify monotonic version). `[COMMUNITY — inferred; not independently confirmed for EP8]`
3. **Dealer tool**: the Professional build sometimes permits re-flash to a *different but supported* version via service actions — requires a genuine SM-PCE02 and a dealer account.

> There is **no public archive** of Shimano STEPS firmware binaries. Any site claiming to host "DU-EP800 v4.2.0" should be treated as unverified — verify by hash against an extraction you performed yourself.

---

## 5. Hardware — drive unit internals

### 5.1 DU-E8000 / DU-EP801 physical layout

`[COMMUNITY + press teardown — emtb-news.de "Shimano Steps E8000 Motor zerlegt", EMTB Forums "STEPS E8000 Motor Service"]`

| Element | Observation |
|---|---|
| Housing | Magnesium alloy, sealed with liquid gasket; opening it requires replacing the gasket |
| Motor | BLDC, integrated planetary reduction, output through a torque-sensing bottom bracket |
| Torque sensor | Separate small PCB at the BB shaft, strain-gauge-based |
| Speed sensor | Separate hall/magnet pickup at rear hub or spoke; signal into drive unit terminal block |
| Power stage | 3-phase inverter driven from drive unit MCU; battery power enters via the high-current battery connector |
| Control PCB | Mainboard with MCU + E-TUBE transceiver + CAN + gate drivers + battery comms interface |
| E-TUBE ports | **4 ports** on DU-EP801; fewer on older units. Each port is power+data pair |
| Accessory power | `ACC` and `LIGHT` screw terminals, 12 V @ 2 A each |
| **Disassembly gotcha** | DU-E7000: PCB is *not* removable without de-soldering — it sits in the way of components. E8000/E7000 are noted as "difficult" to service. `[EMTB Forums motor service thread]` |

### 5.2 Board-level notes

The drive-unit board is organised as three functional blocks:

1. **Comms front-end** — E-TUBE BPSK transceiver (the 8.5 V rail + 1 MHz carrier), CAN transceiver for TL-CA100 / speed / Di2-bridge, UART/CAN to the battery.
2. **Motor control** — MCU with FOC firmware, gate driver, current shunt/Hall sensing, thermal NTC.
3. **Power** — DC-DC from 36 V pack rail down to logic voltages; the 12 V accessory rails derived separately.

The interesting research targets for firmware work are the **comms front-end** (where auth/speed-limit decisions originate) and the **MCU debug port** (§7).

---

## 6. MCU & chipset

### 6.1 Drive unit MCU

Shimano does **not** publish the drive-unit MCU part number in any dealer manual. Two independent lines of evidence constrain it:

- FCC filings for the EP8-era drive units reference a Renesas-family MCU (consistent with the R2A/RL78 or RX families Shimano uses broadly). `[COMMUNITY — inferred from FCC internal photos, not a labelled die]`
- The `reven-project/reven-plugin-etube` plugin (a Reven/IDA bridge "for facilitating reverse engineering Shimano E-Tube firmware") implies the image is a standard instruction set the community disassembles as **Renesas RX** or **ARM Cortex-M**. `[COMMUNITY]`

> **Honest status:** the *authoritative* MCU identification for the EP8 drive unit is not in the public record. Treat any single part number you see claimed online as unverified until you read the laser-marked die off a physical board. What *is* confirmed is the *battery* side (below).

### 6.2 Battery BMS chipset — CONFIRMED by multiple RE efforts

`[COMMUNITY — open-battery.org architecture page; BT-E6000-class board]`

| Element | Part | Notes |
|---|---|---|
| Host MCU | **Renesas R2A240 60F020** | Marked on BT-E6000-class board; runs pack state logic, auth, wake, lock-latch |
| Protection AFE | **TI BQ77PL900** | 5S–10S Li-ion protector, host-mode, over I²C-like bus |
| Thermistors (BT-E6000) | TH002 (near MOSFETs), TH003 (between cells), TH004 | 3× NTC |
| Smart fuse | Surface-mount with **integrated heater** between cell-positive tab and high-side MOSFETs; BMS can *deliberately blow it* | Rating disputed (30 A vs 10 A) |
| Wake chain | Holding **RX high at 3.3 V** → Q024 + Q002 → LDO (IC002) → MCU boots; button presses pulse the serial lines | This is how you wake a loose pack without a bike |

**Design is a two-part BMS** (host MCU + AFE), not a single integrated chip. The significant consequence: the auth logic, the lockout latch, and the "is this a genuine charger/motor" decision all live in **Renesas MCU firmware** — so a bricked pack is often a *firmware state* problem, not a silicon problem.

The `BQ77PL900` is itself programmable and has an open toolchain: `https://github.com/NerdyProjects/BQ77PL900-programmer`.

### 6.3 EP8-era battery interface — CAN

Per open-battery.org and CapnDeCode: first-gen `BT-E60xx` are **UART**, but **public CAN reverse-engineering exists on at least one EP8-era battery interface**. Do **not** project the UART protocol forward onto EP8 batteries — the physical interface and framing differ.

`CapnDeCode/shimano-steps-ep8-canbus-messages-analysis-data` documents the EP8 battery connector (with a 3D-printable mating connector at `https://www.printables.com/model/1658582-shimano-steps-ep8-battery-connector`) and a **dual-USB-CAN bench topology** for capturing charger↔battery traffic:

```
  Charger (Darfon BC/EC) ──power+signal──┐
                                          ├─ USB-CAN A (charger side)
  EP8 battery BT-EN8xx ──────────────────┤
                                          └─ USB-CAN B (battery side)
```

Companion sniffer: `https://github.com/CapnDeCode/multican-sniffer-bridge`.

---

## 7. Debug & extraction

### 7.1 Identifying the debug interface

On a Renesas RL78/RX or ARM Cortex-M part, the candidate debug interfaces are:

| MCU family | Interface | Pins | Tool |
|---|---|---|---|
| ARM Cortex-M | SWD | SWDIO, SWCLK, GND, (VREF, nRESET) | J-Link, ST-Link, Black Magic Probe, `openocd` |
| Renesas RX | E2/E2 Lite FINE | FINED, FINECK, nRESET | Renesas E2 Lite (RTE0T0002LKCE00000R) |
| Renesas RL78 | E1 / E2 Lite OCD | TOOL0, RESET, VDD, GND | E2 Lite; RL78 OCD |
| Renesas R2A240 | Vendor OCD | Typically single-wire TOOL0-style | E2 Lite |

**Finding the pads**: on a Shimano drive-unit board, the debug pads are usually 4–6 unlabelled round/pad test points near the MCU, with one adjacent to a pull-up and one to a pull-down. The pattern that survives: look for a **cluster of 4 pads at 1.27 mm pitch** — that is almost always SWD or FINE.

```bash
# Once SWD is confirmed, dump with OpenOCD
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg \
  -c "init; halt; flash read_bank 0 /tmp/du_ep8_flash.bin 0 0x20000; shutdown"
```

### 7.2 Read-out protection

Two realistic obstruction layers on a production e-bike MCU:

1. **Flash read-out protection (RDP / security bit).** On STM32 that is RDP Level 1 (blocks SWD reads; Level 2 permanently disables debug). On Renesas RX the equivalent is an ID-code / security setting in option bytes.
2. **Option-byte / bootloader CRC.** Even if you can dump, the bootloader may refuse to boot a modified image.

**Practical bypass routes** (ordered by likelihood of success on this class of device):

| Route | Method | Tooling |
|---|---|---|
| **Glitch RDP→L0** | Voltage glitch on VDD during RDP read attempt | ChipWhisperer-Lite / Husky, `crowbar` |
| **Read via bootloader** | If Shimano's own updater exposes a read command, abuse it | Intercept E-TUBE OTA session, replay with read opcode |
| **In-system dump** | Debug on, `flash read_bank` | OpenOCD + ST-Link/J-Link/E2 Lite |
| **Decap** | Acid decap, optical read of flash | Expensive; last resort; loses NVM contents on some parts |
| **Firmware side-channel** | Diff two firmware versions you *can* obtain (old installer vs new) to infer layout and patch points | `bindiff`, `diaphora`, `ghidra` |

### 7.3 Static analysis of the image

```bash
# 1. Identify the image
file du_ep8_flash.bin
binwalk -e du_ep8_flash.bin            # locate sub-images / metadata

# 2. Architecture detection for a Renesas RX image
python3 -c "import capstone; print([h for h in dir(capstone) if h.startswith('CS_ARCH_')])"
# For RX use Cutter/rizin:  rizin -a rx du_ep8_flash.bin

# 3. Ghidra (ARM path)
#    File > Import > Raw, lang: ARM:LE:32:Cortex, base: 0x08000000 (typical STM32) or 0x0 (RX)
ghidraRun du_ep8_flash.bin

# 4. IDA: load as binary, then Edit > Segments > create, set processor to ARM Cortex-M
#    or Renesas RX / RL78

# 5. The Reven plugin for a batch RE workflow
git clone https://github.com/reven-project/reven-plugin-etube
# then install per its README into your Reven install
```

**What to look for in the image:**

- **Speed limit constants.** Search for floats near 25.0, 32.0 / 20.0 (mph), 45.0, 6.25 (25/4), and 5.55. The EU limit is 25 km/h, US Class-1 is 20 mph = 32.19 km/h, JP is 24 km/h. A comparison against a float constant in the assist-cutoff path is the patch site.
- **Region code.** A small enum compared against 0/1/2 (EU/US/JP) or an ASCII string ("EU","US","JP") near a settings block.
- **Auth state.** The 0x30 challenge handler: a 17-byte buffer copy and compare, often near CRC-16/X-25 tables.
- **String literals.** `strings -a -n 5 du_ep8_flash.bin | grep -Ei 'speed|region|limit|auth|challenge|assist|firmware|version'`.

---

## 8. Speed limiter — regional limits, derestriction, region spoof, STUnlocker

### 8.1 The regional limit table

| Region | Legal max assist speed | Notes |
|---|---|---|
| EU / EN15194 | **25 km/h** | Assist must cut off at 25; no throttle allowed |
| US Class 1 | **20 mph ≈ 32.19 km/h** | Pedal-assist only, no throttle |
| US Class 3 | **28 mph ≈ 45.06 km/h** | Pedal-assist + must have speedometer |
| Japan | **24 km/h** | Tightest; also capacity-derated packs (`-A`) |
| AU / NZ | **25 km/h** (EN15194-aligned) | NZ follows EN15194 for e-bikes ≤300 W |

The *drive unit firmware* contains one or more cut-off constants. **Region is a stored configuration value**, set at the factory or by region-specific part numbers, and in practice is what determines which hard-coded limits are active.

### 8.2 How to change region / speed — three routes, by invasiveness

#### Route A — E-TUBE PROJECT settings (official, limited)

E-TUBE PROJECT exposes:
- Wheel circumference (affects displayed speed & ODO)
- Assist character (Eco/Trail/Boost tuning on some units)
- Region/locale (dealer-visible in Professional)
- Firmware update

E-TUBE PROJECT does **not** offer a user-facing "raise speed limit" control. Dealers can set region; that's the official lever, and it's gated behind SM-PCE02 + dealer account.

> **Wheel-circumference trick** — the one "official" lever that changes *displayed* speed without touching firmware: overstate wheel circumference, and the computed speed reads low at the true 25 km/h, so assist continues to a higher *true* speed. The ODO/speed display is then wrong by the same ratio. This is the oldest trick, works on all regions, and the drive unit's own cutoff is *recomputed from wheel circumference* on some firmware — test empirically whether yours does.

#### Route B — commercial tuning devices (plug-in, no firmware patch)

These insert on the **speed-sensor line** or the **E-TUBE bus**, intercept/scale the speed signal so the drive unit believes it is below 25 km/h when it is not.

| Device | Vendor | Target | Mechanism |
|---|---|---|---|
| **SpeedBox 3.3 / 3.3B / 3.1** | SpeedBox (HU) | EP8 / EP801 / E8000 | Bus-side; app-configurable max speed in 5 km/h steps; 3.3B has BLE app |
| **VOLspeed V3 / V4** | VOLspeed (DE) | EP8 / E8000 / EP6 / E6100 | Speed-signal interception; button-configurable, auto-off on power cycle |
| **sIMPLEk** | sIMPLEk (DE) | Various Shimano | Speed-signal scaling |
| **Eplus Advanced Tuning** | eplus (IT) | Shimano & Yamaha | Hidden inside motor cover |

These are **signal-level**, not firmware — they do not modify the drive unit. They are also the devices EN15194 enforcement bodies test for at race/event scrutineering (they can detect a speed-signal discontinuity).

Typical install (SpeedBox class): unplug speed sensor from drive unit → insert module between sensor and drive unit → activate via display button sequence → set max. On EP8 the speed sensor cable is the smaller 2-pin lead on the drive unit terminal block.

#### Route C — STUnlocker (firmware-level, permanent)

**STUnlocker** — `https://www.stunlocker.com` — is a third-party Windows/Android tool that pushes a **modified drive-unit firmware** ("derestricted" or "custom" images) via the official **SM-PCE02** interface. It is the only widely-used route that changes the drive unit's own cut-off constant rather than lying about speed.

**How it works (mechanism, not endorsement):**

1. STUnlocker needs a genuine **SM-PCE02** (or compatible) USB→E-TUBE interface, because it speaks the E-TUBE bootloader to write flash.
2. It reads the current drive-unit firmware version.
3. It selects a matching "unlocked" image for that version (STUnlocker maintains a version-matched image set).
4. It flashes the modified image. The modified image has the speed-limit comparison patched (and often the region byte forced) so the assist does not cut at 25 km/h.
5. Because a *genuine, version-matched* image is required, **a Shimano firmware update that changes the version invalidates the unlock** — the bike reverts to stock and STUnlocker must be re-run against the new version, if an image exists.

**Concrete STUnlocker workflow** (`[COMMUNITY — product documentation summary]`):

```
1. Install STUnlocker on Windows.
2. Connect SM-PCE02 to PC (USB), PC-link cable to a free EW-SD50 E-TUBE port
   (use EW-AD305 if the bike is SD300).
3. Power the bike on. STUnlocker enumerates the drive unit.
4. Read current firmware version + region  → record them.
5. Choose the unlock profile:
     - "Unlock speed"      → removes 25 km/h cut-off
     - "Set region"        → forces region byte (EU→US/JP/etc.)
     - "Custom assist"     → torque/assist curve (see §9)
6. Flash. Do not interrupt power.
7. Verify: display shows new max; ride test at >25 km/h with assist on.
```

**Warnings that are engineering facts, not legal hedges:**
- A power interruption mid-flash bricks the drive unit (no recovery without an ST-Link on the internal SWD pads — §7).
- A *wrong-version* image bricks or misbehaves.
- Once flashed, an official E-TUBE PROJECT update will overwrite the unlock.

#### Route D — the "region spoof" (firmware/EEPROM patch, no third-party tool)

If you have a firmware dump (§7), the region/limit patch can be done manually:

1. **Locate the limit constant.** In the assist-cutoff routine, find the float compare. Candidates: `25.0` (`0x41C80000`), `32.19`, `24.0`, `45.06`.
2. **Locate the region byte.** Search for a small enum array compared against 0/1/2 near the settings block, or ASCII `"EU"`/`"US"`/`"JP"`.
3. **Patch** — two options:
   - *Raise the constant* (e.g. `25.0 → 45.0`) — changes the numeric cut-off.
   - *Force the region byte* (e.g. `0x00 (EU) → 0x01 (US)`) — the firmware then uses the US limit and US assist table.
4. **Fix checksums.** The image likely has a CRC over the code region and a header version/CRC. Recompute both.
5. **Reflash** via SM-PCE02 + a scripted E-TUBE bootloader session, or via SWD if you have it.

```python
# Example: patch a float constant in a raw image and fix a simple sum-checksum
import struct
img = bytearray(open("du_ep8_flash.bin","rb").read())
old = struct.pack("<f", 25.0)          # 00 00 C8 41
new = struct.pack("<f", 45.0)          # 00 00 34 42
off = img.find(old, 0x8000)            # search code region only
print("candidate at", hex(off))
# verify it's an operand, not data; then:
# img[off:off+4] = new
# recompute CRC over [0x0:size] if the format requires it
```

> The community's consensus: EP8 drive-unit firmware does **more** than one cut-off compare — there are usually several checks (assist table cap, motor current roll-off, a second sanity compare). A single-constant patch is often insufficient; STUnlocker's value is that it ships a *whole-image* modification, not a one-byte hack.

---

## 9. Throttle & power tuning

STEPS drive units are **pedal-assist only** by design — there is no throttle input on DU-E/EP units, and the assist enable is conditional on torque + cadence from the torque sensor and the speed sensor. There is **no throttle wire** to short. "Throttle" for Shimano therefore means *assist-profile tuning*, not adding a twist grip.

### 9.1 What is tunable

| Parameter | Official (E-TUBE) | Aftermarket (STUnlocker) | Effect |
|---|---|---|---|
| Assist character (Eco/Trail/Boost) | Yes (some units) | Yes | Torque-vs-cadence response curve |
| Max assist torque | No | Yes (custom image) | Higher Nm ceiling; **risks motor/gear** |
| Assist cut-off speed | Region-locked | Yes | §8 |
| Walk assist | Yes (enable/disable) | — | Low-speed push |
| Start-up assist | Limited | Yes | Throttle-like from standstill (still requires pedal) |
| Wheel circumference | Yes | Yes | Speed/ODO calibration |

### 9.2 The torque-sensor dependency

Because assist requires a valid torque signal, any "throttle" hack must synthesise torque. The realistic approaches:

1. **Torque-sensor emulation** at the BB sensor connector — inject a fixed or pedal-scaled voltage to the drive unit's torque input. This is the closest thing to a throttle, but it bypasses the human-input safety gate and is exactly what firmware sanity-checks (a constant torque with zero cadence is a tell).
2. **Cadence spoofing** via a signal generator on the speed/cadence line.
3. **Firmware assist-table patch** — raise the multipliers in the assist table so a lighter pedal input yields more torque. This is a *power* increase, not a throttle; the human gate remains.

### 9.3 What breaks

- Over-torque beyond ~85 Nm is outside the gearbox rating; the EP8 internal gearset is a known weak point when abused. Torque above design also pushes current beyond the power stage's thermal budget.

---

## 10. BMS & charger handshake — **the elimination core**

This is where the most actionable, real, byte-level material exists. Two distinct protocol families:

```
┌──────────────────────────────────────────────────────────────────────────┐
│  FAMILY 1 — 1st-gen BT-E60xx / BT-E80xx : 2-wire UART, 9600 8N1            │
│  FAMILY 2 — EP8-era BT-EN8xx : CAN on the battery connector                │
└──────────────────────────────────────────────────────────────────────────┘
```

### 10.1 FAMILY 1 — the 1st-gen UART handshake (fully byte-mapped)

`[COMMUNITY — open-battery.org, gregyedlik/BT-E60xx, rolandvs/shimano, Yedlik wiki; corroborated by multiple RE efforts]`

#### 10.1.1 Wire & framing

| Property | Value |
|---|---|
| Physical | **2-wire UART**, TX + RX, 3.3 V logic |
| Baud | **9600** |
| Framing | **8N1** |
| Frame | prefix, header, length, payload, **CRC** (`CRC-16/X-25` family) |
| Roles | **Charger = dumb poller**; **battery = smart side** with charging-state logic |
| Power | Charge/discharge MOSFETs are **enabled by the battery** after a valid handshake |

#### 10.1.2 The authentication exchange — command 0x30

| Property | Value |
|---|---|
| Command | **0x30** |
| Challenge | **17 bytes** |
| Response | **18 bytes** |
| Strictness | Rejects structurally-correct random payloads; rejects badly-timed bursts |
| **Replay** | **Accepts a replay of a previously valid exchange, then enables full operation** |
| Direction | **One-way**: battery validates charger/motor; the other side doesn't validate the battery |
| Per-bike pairing | **None** — family/protocol handshake only |

#### 10.1.3 The charger handshake byte you will actually see

| Sequence | Meaning |
|---|---|
| `0x30, 0x00` | Healthy pack, handshake good → charge enabled |
| `0x30, 0x25` | **Bricked / locked BMS** → charger aborts |

So a charger that "blinks an error" on a dead pack is, at the wire level, receiving `0x30 0x25`.

#### 10.1.4 What this means for third-party batteries — the hard limit

> **"No: a tool can enable charge/discharge on a loose battery, but cannot run a Shimano motor without an original battery and cannot enable custom batteries on Shimano bikes."**
> — open-battery.org, on whether the architecture is open

This is the crucial asymmetry versus Yamaha (see [[02-Analysis/Notes/Yamaha]] §10):

- **You CAN**: wake a loose pack, enable its charge and discharge FETs, charge it off a bench supply/Pi, discharge it into a load. `gregyedlik/BT-E60xx` does exactly this.
- **You CANNOT (1st gen)**: run a Shimano *motor* off a custom battery. The motor side, not the battery side, is the wall — the battery only validates the charger/motor, but the *motor* also requires an authentic battery. The emulator would have to sit on the **battery side pretending to be the pack**, and no public tool does the full motor-side impersonation.

#### 10.1.5 The tool that works: `gregyedlik/BT-E60xx`

`https://github.com/gregyedlik/BT-E60xx` — "Communication with Shimano batteries to enable their free use."

```
- Listens to, records, and plays back the battery UART.
- Ships with a recorded communication set, so you can use it WITHOUT a bike to record from.
- Runs on a Raspberry Pi + 3.3 V-serial UART tap.
- On start: battery LEDs come on; power connectors enabled for charge AND discharge.
- Compatible (tested): BT-E6000, BT-E6001, BT-E6010.
- Suspected compatible (same chargers): BT-E8010, BT-E8014, BT-E8016, BT-E8035, BT-E8036.
- Explicitly does NOT: run a Shimano motor without original battery, or enable custom
  batteries on Shimano bikes.
```

Typical setup (per repo, paraphrase):

```bash
# 1. 3-pin access to the battery comms: TX, RX, GND (3.3 V)
#    (community has 3D-printed the BT-E60xx connector)
# 2. Raspberry Pi UART at /dev/serial0, 9600 8N1
sudo raspi-config   # enable serial hardware, disable console on serial
python3 bt_e60xx.py --port /dev/serial0 --replay recorded_session.bin
# -> pack wakes, LEDs on, FETs enabled
```

The recorded session is the *replay* payload. Because the pack accepts replay (§10.1.2), a recorded login is enough to unlock charge/discharge.

#### 10.1.6 A worked charger-emulation payload (structure)

Because the battery is the smart side, the thing you emulate to charge a pack off a bench supply is the **charger**, i.e. you send the *poll* pattern and answer nothing that the pack doesn't need, OR you replay the pack's own side to a charger. Which one you emulate depends on goal:

| Goal | Emulate | Payload source |
|---|---|---|
| Charge a loose pack on a bench supply | **The charger** (poll) | Any real charger capture; or the repo's recorded set |
| Make a charger charge a pack with dead comms board | **The battery** | Full pack login: `0x30` + 17-byte challenge response |
| Discharge a pack into a load | **The battery** (to a motor-side sink) | Pack login |

The `0x30` frame layout the community uses (open-battery.org / Yedlik), simplified:

```
 offset  len  field
 ------  ---  ----------------------------------------
  0       1   prefix (sync)
  1       1   header
  2       1   length
  3       1   command = 0x30
  4      17   challenge bytes (charger→battery)  or
              18 bytes response (battery→charger)
 ...      2   CRC-16/X-25 over the frame
```

A replay tool needs only: the exact byte string of a previously-captured valid `0x30` exchange, inserted with correct timing. `gregyedlik/BT-E60xx` ships exactly such a set.

#### 10.1.7 Wake chain — powering a loose pack without a bike

Before any comms, the pack must wake. On BT-E6000 (`[COMMUNITY]`):

```
                3.3 V held on RX
                      │
                      ▼
   ┌─── Q024 ───► Q002 ───► LDO IC002 ───► MCU boots
   (button presses simply pulse the serial lines)
```

Concrete bench procedure:

```
1. Identify the pack's UART TX/RX/GND pins (3.3 V logic).
2. Tie RX high to 3.3 V (through ~1 kΩ — do NOT hard-tie to the 36 V rail).
3. Pack MCU boots; LEDs should blink / turn on.
4. Open UART at 9600 8N1; you should see the pack emitting its status frames.
5. Send / replay the 0x30 login; FETs enable; charge port goes live.
```

**Safety-critical note from the source:** the pack treats unexpected current draw as an attack. Drawing current from the pack when it is *not* in a valid handshake state can trip the AFE into an "AFE Fault" that is **persistent and often unrecoverable** — this is the deep-discharge lockout (§10.1.8). Do the handshake *first*, then load.

#### 10.1.8 Deep-discharge lockout vs protection trip

| State | Signature | Prognosis |
|---|---|---|
| **Protection trip** | Button gives no LEDs; pack otherwise fine | **Recoverable**: connect charger once to deactivate protection |
| **Latched lockout / brick** | Button gives a momentary 5-LED flash; charger blinks error; **cells often measure healthy** | Usually **terminal**: host MCU latched a persistent flag; charger aborts with `0x30 0x25` |

This is why "the pack is dead but cells are at 3.7 V" is a **firmware** problem, not a cell problem. The host MCU (Renesas R2A240) latched it. No public tool clears it.

### 10.2 FAMILY 2 — EP8-era CAN battery interface

Different animal. Public work: `CapnDeCode/shimano-steps-ep8-canbus-messages-analysis-data`.

**Hardware you need:**

- The **3D-printable EP8 battery connector** (`https://www.printables.com/model/1658582-shimano-steps-ep8-battery-connector`) — the shell has the power blades and signal/socket side; you add blades/contacts + wiring.
- **Two USB-CAN adapters** (one charger side, one battery side) to tap bidirectionally between a Darfon/Shimano charger and the pack.
- Wago splices + the round charger/bike harness connector in the loop.

```
  Charger (Darfon) ──(round harness)──┬─────────────► USB-CAN A
                                       │  EP8 battery
                                       └──(printed connector)──► USB-CAN B
```

**Sniffing:**

```bash
git clone https://github.com/CapnDeCode/multican-sniffer-bridge
# record charger-side and battery-side simultaneously; the bridge merges timestamps
# analyze: CAN IDs per direction, identify the auth/handshake ID, and any
# periodic "charger present" heartbeat
```

**Status of the EP8 battery protocol in the public record:** partial. The repo tracks *hypotheses*, not a finished byte map. Treat EP8 battery CAN as **research-open**. Unlike the 1st-gen UART, there is **no published replay-based emulator for EP8 packs** as of this writing.

### 10.3 Third-party battery support — the bottom line, per family

| System | Third-party battery possible? | How | Tool |
|---|---|---|---|
| 1st-gen STEPS (BT-E60xx/E80xx), *charging only* | **Yes** | Replay login to enable FETs, charge off bench | `gregyedlik/BT-E60xx`, recorded set |
| 1st-gen STEPS, *running the motor* on 3rd-party | **No (public)** | Motor requires authentic pack; no motor-side impersonator | — |
| EP8-era (BT-EN8xx), any third-party use | **No (public)** | CAN, no published emulator | research-open |
| Third-party **licensed** packs (Darfon, Trend Power) | **Yes** | Shimano "third-party battery service program" — these are *enrolled* partner packs, factory-authenticated | dealer program |

There **is** a sanctioned path: the **Darfon / Trend Power** partner program. Those are not BT-E packs but licensed third-party packs handled through Shimano's program; they authenticate because Shimano enrolled them.

### 10.4 Charger support — what chargers work, and what a "bypass" means

| Charger | Model | Output | Compatible packs |
|---|---|---|---|
| EC-E6002 | STEPS standard | 1.8 A / 42 V | BT-E60xx |
| EC-E8004 | eMTB fast | **4–4.6 A** / 42 V | BT-E80xx |
| EC-EN8xx (EP8-era) | fast | ~4 A / 42 V | BT-EN8xx |
| SM-BTE60 / SM-BTE80 | off-bike adapters | — | round-port E6/E8; integrated BT-E8035/BT-E8036 |
| Canyon BC001 (OEM) | — | — | referenced in Chrismettal's test rig |

**To use a non-Shimano charger (e.g. Grin Cycle Satiator, bench supply):**

1. **The pack will refuse to charge** unless the charger performs the 0x30 handshake. A dumb supply connected to the pack's charge port gets `0x30 0x25`-equivalent behaviour (no FET enable).
2. **The bypass** is to put the pack into "charge enabled" state yourself — replay the login (§10.1.5) — then apply charge current from your supply at ≤ the pack's rated current. The pack's BMS still enforces cell overvoltage, so your supply must be CC/CV at the pack's max voltage (42.0 V for 10S Li-ion).
3. **Do NOT** apply charge before the handshake — same lockout risk as §10.1.7.

Wiring a Satiator to a Shimano charge port is a known community project (EMTB Forums "Charging Shimano battery more rapidly"), but note the *charge port is not the discharge port* on external packs — the Ladebuchse (charge socket) and Lastbuchse (load socket) are separate on BT-E8010/E8016.

### 10.5 Charger/battery socket repair (adjacent, useful)

- **Security Torx** T8H / T10H / T20H required to open packs.
- Charge socket is the #1 wear point; replacing it with a sturdier connector locks the pack to its own repaired charger.
- **Er71 is a comms fault, not a brick** — usually a connector-fit issue; shim + dielectric grease fixes it, and the dealer bulletin is a T8 shim procedure.

---

## 11. Third-party battery support — a build-notes summary

**If your goal is a DIY pack on a STEPS bike, the honest engineering assessment:**

1. **1st-gen, charge/discharge only** → fully feasible. Use `gregyedlik/BT-E60xx` + a Pi + 3.3 V UART. Build the pack as 10S (36 V nominal, 42 V max CC/CV). Handshake before load. This gets you a *working charger substitute* and a *bench-testable pack*, not a running bike.
2. **1st-gen, running the bike** → not publicly solved. The motor-side wall is the gap. Possible research directions: (a) a man-in-the-middle that sits between a *genuine* pack and the motor and forwards only the frames the motor needs while the *power* comes from your pack — this requires the genuine pack to be present (defeats the purpose), or (b) full motor-side pack impersonation, which requires capturing the motor↔pack exchange and characterising what the *motor* checks (unknown publicly).
3. **EP8-era** → research-open. The 3D-printed connector + dual-CAN sniffer is the entry point; the auth frame is unidentified.

---

## 12. Third-party charger support — a build-notes summary

- **Feasible**: bench-supply charging of a 1st-gen pack *after* a replay login.
- **Feasible**: replacing a failed charger with any CC/CV supply at 42 V, capped at the pack's rated current, provided the handshake is emulated.
- **Not feasible without work**: EP8-era fast charging from a stock supply.
- **Never**: charge through the *load* socket, or exceed 4.2 V/cell (42.0 V pack), or charge a pack whose BMS has latched.

---

## 13. Install & use manual

### 13.1 E-TUBE PROJECT (mobile)

```
1. Install "E-TUBE PROJECT for Mobile" (iOS/Android).
2. Power the bike on (display on).
3. App > Connect > select your SC-* display over BLE.
4. Firmware update: App > "Update" > per-component versions listed > update.
5. Settings: wheel circumference, assist character, walk mode, etc.
   (Speed limit / region is NOT exposed here.)
```

### 13.2 E-TUBE PROJECT for Windows (Professional V5) + SM-PCE02

```
Hardware:
  - SM-PCE02 USB PC-linkage device (a.k.a. SM-PCE2)
  - PC link cable: SD50 type (Y7EA03100) and/or SD300 type (Y79M9801T)
  - Adapter EW-AD305 if you need SD300↔SD50
  - Junction-B SM-JC40/SM-JC41 to make a spare EW-SD50 port if you have none

Procedure:
1. Connect SM-PCE02 to PC via Micro-USB (directly — no hub; manual says so).
2. Connect the SD50 (or SD300+adapter) cable to a spare EW-SD50 E-TUBE port.
3. Power bike ON. App requests the SM-PCE connection → accept.
4. E-TUBE PROJECT Professional enumerates all components.
5. Reads: pack cycle count, health %, error log, firmware version, leakage check → export PDF.
6. Updates: firmware per component.
```

SM-PCE02 spec (from Shimano UM-7EA0C): USB 2.0 Full-Speed, PC side Type-A, device side **Micro-B** (SM-PCE02) or Mini-B (SM-PCE1), rated 2.5 W.

Legacy mapping: **V4 line → SM-PCE1** (and **SM-BCR2** charger as PC interface); **V5 line → SM-PCE02 only**.

### 13.3 STUnlocker

```
Hardware: SM-PCE02 + PC-link cable + (EW-AD305 if EP8/SD300).
Software: STUnlocker (Windows, from stunlocker.com).

1. Connect SM-PCE02 to PC + bike E-TUBE port.
2. Bike ON.
3. STUnlocker > Read: shows drive unit, firmware version, region.
4. Choose profile (unlock speed / set region / custom assist).
5. Flash. WAIT. Do not power off.
6. Verify with bike display + ride test.
```

### 13.4 1st-gen battery bench tool (`gregyedlik/BT-E60xx`)

```
Hardware: Raspberry Pi + 3.3 V UART tap to pack TX/RX/GND + bench CC/CV supply.
1. Enable Pi serial: sudo raspi-config -> Interface -> Serial (hardware on, console off)
2. Wire TX/RX/GND (3.3 V), tie RX high to wake if needed.
3. python3 bt_e60xx.py --port /dev/serial0 --replay <recorded_session>
4. LEDs on -> FETs enabled -> charge from bench supply at <= rated A, 42.0 V max.
```

### 13.5 EP8 CAN sniff bench (CapnDeCode)

```
Hardware: 3D-printable EP8 battery connector + 2x USB-CAN adapters + Wago splices.
1. Print connector, add blades/contacts.
2. Insert between charger and pack, tap each direction to a separate USB-CAN.
3. git clone https://github.com/CapnDeCode/multican-sniffer-bridge
4. Record; analyze per-direction CAN IDs.
```

---

## 14. Tools & software — master list

| Tool | Type | Use | Source |
|---|---|---|---|
| **E-TUBE PROJECT for Mobile** | Free app | Consumer firmware + settings | App stores |
| **E-TUBE PROJECT for Windows (V5)** | Free SW | Full firmware + diagnostics (needs SM-PCE02) | bike.shimano.com |
| **SM-PCE02** | HW | USB→E-TUBE PC-linkage; V5 only | Shimano |
| **SM-PCE1** | HW | Legacy USB→E-TUBE; V4 | Shimano |
| **SM-BCR2** | HW | Charger acting as PC interface (legacy) | Shimano |
| **EW-AD305** | HW | SD300↔SD50 adapter | Shimano |
| **SM-JC40 / SM-JC41** | HW | Junction-B, spare EW-SD50 port | Shimano |
| **STUnlocker** | SW | Firmware-level speed/region unlock | stunlocker.com |
| **SpeedBox 3.3 / 3.3B / 3.1** | HW | Signal-level derestrict (EP8/EP801/E8000) | SpeedBox |
| **VOLspeed V3 / V4** | HW | Signal-level derestrict | VOLspeed |
| **sIMPLEk** | HW | Signal-level speed scaling | sIMPLEk |
| **epike_bus_dump** | SW | Demodulate+decode EP800 bus (5 MSps unsigned byte) | `palosaari/epike_bus_dump` |
| **Shimano-E-Tube** | RE notes | E-TUBE physical layer captures | `Chrismettal/Shimano-E-Tube` |
| **reven-plugin-etube** | Plugin | Reven/IDA aid for E-TUBE firmware RE | `reven-project/reven-plugin-etube` |
| **BT-E60xx** | SW | Listen/record/replay 1st-gen battery UART | `gregyedlik/BT-E60xx` |
| **rolandvs/shimano** | RE notes | Shimano battery RE | `rolandvs/shimano` |
| **Yedlik wiki** | Docs | BT-E60xx/E80xx knowledge base | `wiki.yedlik.com` |
| **OpenBattery Shimano section** | Docs | Architecture, auth, service tools | open-battery.org |
| **capn decode EP8 CAN data** | Dataset | EP8 charger↔battery captures + plots | `CapnDeCode/...` |
| **multican-sniffer-bridge** | SW | Dual-USB-CAN sniffer/router | `CapnDeCode/multican-sniffer-bridge` |
| **BQ77PL900-programmer** | HW+SW | Program the TI AFE | `NerdyProjects/BQ77PL900-programmer` |
| **Ghidra / IDA / Cutter(rzin) / binwalk** | SW | Static analysis | — |
| **ChipWhisperer** | HW | Glitch RDP, fault attacks | newae.com |
| **Saleae Logic / MSO5000 / RTL-SDR** | HW | Capture E-TUBE + battery UART | — |

---

## 15. ASCII diagrams

### 15.1 End-to-end signal path — where each attack sits

```
                          ┌──────────────────────────────────────────┐
                          │            SPEED-LIMIT DECISION           │
                          │   (inside drive-unit firmware, §8)        │
                          └───────────────┬──────────────────────────┘
       speed sensor                          │ compares to 25.0 km/h
    (hall/magnet, rear wheel)               │ (EU) / 32.19 (US) / 24 (JP)
         │                                  ▼
         │ speed pulses              ┌───────────────┐
         └──────────────────────────►│  DU-EP8xx     │
                                     │  drive unit   │
   ┌───────── ROUTE B (plug-in) ─────┤  [MCU]        │
   │  SpeedBox / VOLspeed / sIMPLEk │               │
   │  scale or intercept speed ─────┤               │
   └────────────────────────────────►│  E-TUBE      │
                                     │  4 ports     │
                                     └───┬───────┬──┘
                                         │       │
                     E-TUBE (8.5 V+1 MHz)│       │ high-current + UART/CAN
                                         ▼       ▼
                              ┌─────────────┐  ┌──────────────┐
                              │  SC display │  │  BT battery   │
                              │  + SW       │  │  [Renesas    │
                              │  + Di2 RD   │  │   R2A240]    │
                              └─────────────┘  │  + BQ77PL900 │
                                                └──────┬───────┘
                                                       │
   ┌───────── ROUTE A (official) ──────────────────────┼──────────────┐
   │  E-TUBE PROJECT + SM-PCE02 → settings/firmware    │              │
   └────────────────────────────────────────────────────┘              │
   ┌───────── ROUTE C (firmware) ──────────────────────┐               │
   │  STUnlocker + SM-PCE02 → flash modified DU image  │               │
   └────────────────────────────────────────────────────┘               │
                                                                        ▼
                                                               ┌────────────────┐
                                                               │  EC charger    │
                                                               │  (poll 0x30)   │
                                                               └────────────────┘
                                                                        ▲
   ┌───────── §10 (handshake) ───────────────────────────────────────────┘
   │  Battery validates charger/motor via UART 0x30 (1st-gen) or CAN (EP8)
   │  Replay accepted → FETs enable → charge/discharge possible
   └──────────────────────────────────────────────────────────────────────
```

### 15.2 1st-gen battery UART handshake — timing

```
  charger ──┬─────[ 0x30 + 17-byte challenge ]─────► battery
            │                                             │
            │                                     validates (strict timing)
            │                                             │
  charger ◄─┴─────[ 18-byte response ] ──────────────────┘
                                                    │
                                          FETs ENABLE (charge + discharge)
                                                    │
                          healthy: first reply 0x30 0x00
                          bricked: first reply 0x30 0x25  ← charger aborts
```

### 15.3 E-TUBE tap wiring

```
   EW-SD300 cable (cut)          red ────┤ 100 nF ├────► ADC / SDR input
                                          (DC block)
                                  black ─────────────────► GND
                                  
   bike ON  : 8.5 V DC + 1 Vpp BPSK @ ~1 MHz
   bike OFF : 7.5 V DC, no comms
   idle     : 500 ms burst every 1000 ms
```

### 15.4 Drive-unit debug pad hunt (SWD/FINE)

```
   ┌───────────── MCU ─────────────┐
   │  (4 pads @ 1.27 mm pitch)      │
   │   ● ● ● ●                      │   ← likely SWDIO / SWCLK / GND / nRESET  (ARM)
   │   or FINED / FINECK / nRESET   │   ← Renesas RX FINE
   │   or TOOL0 / RESET / VDD / GND │   ← Renesas RL78
   │                                │
   │   [option bytes / security bit]│   ← RDP Level 1/2 on STM32-class
   └────────────────────────────────┘        ID-code on Renesas RX
```

---

## 16. References

**OEM / primary**
- Shimano dealer manual EP8/EP6/EP5 (DM-DUE001): `https://si.shimano.com/en/pdfs/dm/DUE001/DM-DUE001-04-ENG.pdf`
- Shimano CAN adapter (DM-EX0004, TL-CA100): `https://si.shimano.com/en/pdfs/dm/EX0004/DM-EX0004-00-ENG.pdf`
- Shimano cycle computer / switch parts (DM-SCSW001/002)
- Shimano SM-PCE1 SI: `https://si.shimano.com/en/pdfs/si/7EA0A/SI-7EA0A-002-00-Eng.pdf`
- Shimano PC-linkage device UM (UM-7EA0C): `https://si.shimano.com/en/pdfs/um/7EA0C/UM-7EA0C-001-ENG.pdf`
- Shimano SM-PCE02 EV: `https://si.shimano.com/en/ev/SM-PCE02-4486`
- Shimano STEPS battery/parts manual (DM-BT0001): `https://si.shimano.com/en/pdfs/dm/BT0001/DM-BT0001-04-ENG.pdf`
- E-TUBE PROJECT Windows download: `https://bike.shimano.com/de-DE/e-tube/project/forwindows.html`
- Shimano ABS power split cable spec (E-TUBE / UART flags): `https://productinfo.shimano.com/en/spec/e-bike-abs-power-split-cable`

**Community reverse-engineering / datasets**
- Chrismettal, Shimano-E-Tube (physical layer, SD300, EP801): `https://github.com/Chrismettal/Shimano-E-Tube`
- palosaari, epike_bus_dump (EP800 bus demod + CAN IDs): `https://github.com/palosaari/epike_bus_dump`
- CapnDeCode, EP8 CAN analysis data: `https://github.com/CapnDeCode/shimano-steps-ep8-canbus-messages-analysis-data`
- CapnDeCode, multican-sniffer-bridge: `https://github.com/CapnDeCode/multican-sniffer-bridge`
- EP8 3D-printable battery connector: `https://www.printables.com/model/1658582-shimano-steps-ep8-battery-connector`
- reven-project, reven-plugin-etube: `https://github.com/reven-project/reven-plugin-etube`
- gregyedlik, BT-E60xx (replay tool): `https://github.com/gregyedlik/BT-E60xx`
- rolandvs/shimano: `https://github.com/rolandvs/shimano`
- Yedlik wiki BT-E60xx/E80xx: `https://wiki.yedlik.com/books/shimano-bt-e60xx-and-bt-e80xx`
- NerdyProjects, BQ77PL900-programmer: `https://github.com/NerdyProjects/BQ77PL900-programmer`
- TI BQ77PL900 datasheet: `https://www.ti.com/lit/ds/symlink/bq77pl900.pdf`
- OpenBattery Shimano (architecture, auth, service tools, glossary): `https://open-battery.org/docs/shimano/steps-1stgen-bt-e/architecture/`
- EEVblog, Shimano Di2 modulation (BPSK discovery): `https://www.eevblog.com/forum/projects/shimano-di2-modulation/`

**Forums / teardowns**
- emtb-news.de, E8000 zerlegt: `https://www.emtb-news.de/news/shimano-steps-e8000-zerlegt/`
- EMTB Forums, STEPS E8000 Motor Service: `https://www.emtbforums.com/threads/steps-e8000-motor-service.16542/`
- EMTB Forums, disassembled STEPS motor pics: `https://www.emtbforums.com/threads/disassembled-steps-motor-pics-wanted.11906/`
- EMTB Forums, Reviving a dead BT-E8010 (charger negotiation scope): `https://www.emtbforums.com/threads/reviving-a-dead-bt-e8010-battery.26456/`
- EMTB Forums, Charging Shimano battery more rapidly: `https://www.emtbforums.com/threads/charging-shimano-battery-more-rapidly.3032/`
- Endless Sphere, Hacking Ultegra Di2: `https://endless-sphere.com/sphere/threads/hacking-ultegra-di2.44428`
- Fit My E-bike, Shimano charge plug pinout: `https://fitmyebike.com/connector-shimano-charge`

**Tools / vendors**
- STUnlocker: `https://www.stunlocker.com`
- SpeedBox: `https://www.speedbox-tuning.com` (and resellers)
- VOLspeed: `https://www.volspeed.de`
- eplus Advanced Tuning: `https://eplus.bike`
- ebiketuner Shimano guide: `https://ebiketuner.com/blogs/news/how-to-derestrict-an-ebike-with-a-shimano-motor`

---

*See companion note: [[02-Analysis/Notes/Yamaha]] — same structure, and the Yamaha side has the *complete* 19-byte battery frame and a working open-hardware emulator, which is where the most directly reusable handshake-elimination code lives.*
