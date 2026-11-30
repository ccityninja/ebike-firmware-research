---
title: KT / Kunteng & Generic S06S/S12S Controllers — Firmware, UART Protocol & Derestriction
vendor: Kunteng (KT), BMSBattery S-series, generic clones
mcu: STM8S105 (S06S/KT36) / STM8S207 (S12S, higher-end)
bus: UART 9600 8N1 to LCD; P/C parameter block in EEPROM
status: active-research
tags: [ebike, firmware, kt, kunteng, stm8, osec, uart]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** The "KT" controller is the cheap, no-name motor brain found on a huge share of budget e-bikes. It's really two little computers — the controller and the handlebar display — connected by a simple serial wire (UART, a plain 3-wire data link) and it's unusually open: the display is the "trusted boss" that tells the controller things like "what speed limit?" and "what assist level?", so either replacing that display with a tiny microcontroller or reflashing the controller (with a free community firmware called OSEC, built around an STM8 chip) hands you the whole settings menu. The easy win needs no soldering or flashing: you can poke at the setup menu (the P- and C-parameters) on the display, or fake the display's message with the speed limit set to "unlimited" (`0x00`). The honest limits: it's a basic voltage-only system with no battery handshake and no charger talking, so any normal battery and charger work fine, but the real cap is the hardware (6 big power transistors and one current-measuring shunt) — pushing 750 W+ uphill will cook it no matter what the firmware says. The catch on some cheap boards (the "ZWS" version): they have no phase-current sensor, so the free firmware's motor control runs in a degraded mode.

The "KT controller" family is the **largest installed base of cheap, hackable e-bike controllers in the world**. Kunteng (KT) builds the controller *and* the KT-LCD3/LCD5/LCD7 displays as a matched pair. BMSBattery sold the same silicon as the **S06S (6-FET, 250–350 W)** and **S12S (12-FET, 500 W)**. Countless no-name units are clones.

| Model | FETs | Typical power | MCU | Notes |
|---|---|---|---|---|
| KT36/48 SVP | 6 | 250–500 W | STM8S105 | **Has phase-current sensor** → real FOC possible |
| KT36/48 ZWS | 6 | 250–350 W | STM8S105 | **No phase-current sensor** → OSEC FOC degraded, uses interpolation |
| S06S | 6 | 250–350 W | STM8S105 | Original BMSBattery name |
| S12S | 12 | 500 W | STM8S207 | More flash/RAM; OSEC supports it |
| KT36/48 SVPR | 6 | 350–500 W | STM8S105 | Regenerative |
| KT-LCD3 / LCD5 / LCD7 | — | — | own MCU | Display; **maps C/P params differently** on LCD3 vs LCD5 |

The important structural fact: **the controller and the display are two independent computers talking UART, and the display holds most of the user-facing configuration.** That is why KT is "hackable via UART" — you can replace the display with a microcontroller and own the whole configuration surface, or replace the controller firmware (OSEC) and own the control loop. The two projects are complementary and share a code lineage.

**Project lineage:** casainho's 2017–2018 "Flexible OpenSource firmware for Kunteng KT-LCD3" (Endless Sphere thread 94070) was the direct ancestor of the TSDZ2 OSF. **stancecoke's OSEC** (`BMSBattery_S_controllers_firmware`, 151★, 541 commits, last active 2022) is the mature controller-side project. Both are STM8 + SDCC.

# 2. Module Communications Topology

```
                 ┌───────────────────────────────────────────┐
                 │            CONTROLLER (ST S06S / KT)       │
                 │                                           │
   B+ ──────────►│  ┌───────────────┐  6×PWM    ┌────────┐  │
   B− ──────────►│  │  STM8S105     │──────────►│  FETs  │──┼──► motor 3φ
                 │  │  (or S207)    │           └────────┘  │
                 │  └──┬───────┬────┘                        │
                 │     │ UART  │ ADC: shunt, Vbatt, temp      │
                 │  5V/GND/TX/RX                             │
                 └─────┼───────┼────────────────────────────┘
                       │       │
          ┌────────────▼──┐  ┌─▼────────────┐  ┌─────────────┐
          │ KT-LCD3/5/7   │  │ Hall A/B/C   │  │ PAS sensor  │
          │ (own MCU,     │  │ Throttle 0-5V│  │ Brake switch│
          │  holds C/P    │  │ Temp (10k)   │  │             │
          │  parameter    │  └──────────────┘  └─────────────┘
          │  block)       │
          └───────────────┘
                       │
                       └─► 4-pin: +36/48V, GND, TX, RX  (9600 8N1)
```

**Critical: the display connector also carries the controller's power-on line.** With no display fitted you must **bridge red→blue** on the display connector or the controller never leaves standby. OSEC's FAQ documents this explicitly; the blue-wire current is small so a low-current toggle switch suffices.

# 3. Bus Protocol — UART 9600 8N1

The KT display bus is 9600 8N1 TTL, 5 V, with fixed-length frames in both directions at ~10 Hz. Header in the display→controller direction begins `0x42 0x54 0x51 ...` ("BTQ"). Every frame ends in a byte-sum checksum. Frame layout (documented in the casainho KT-LCD3 OSF and stancecoke's OSEC `LCD` sources):

### Controller → Display frame

| Byte | Meaning |
|---|---|
| 1 | `0x42` header |
| 2 | `0x54` |
| 3 | `0x51` |
| 4 | `0xA8` (variant marker) |
| 5 | `0x3D` |
| 6 | speed / wheel-period LOW |
| 7 | speed HIGH |
| 8 | battery current (offset binary) |
| 9 | battery voltage / SOC-derived bars |
| 10 | **status flags**: brake, PAS active, motor running, undervoltage, throttle valid |
| 11 | **error code** (see table) |
| 12 | temperature |
| 13 | speed × 10 or rpm LOW |
| 14 | checksum |

### Display → Controller frame

| Byte | Meaning |
|---|---|
| 1 | `0x42` header |
| 2 | `0x54` |
| 3 | `0x51` |
| 4 | **assist level** (0 = off, 1–5 = levels, 0xFF = walk mode) |
| 5 | lights on/off |
| 6 | **wheel size index** (encodes circumference, P1-derived) |
| 7 | **max speed** (encoded: 0 = unlimited, 1–… = km/h) |
| 8 | throttle-enabled flag / PAS-vs-throttle mode |
| 9 | checksum |

The byte positions for assist and max-speed are the ones people actually touch. Because the controller trusts the display, **a spoofed display frame with `max speed = 0` disables the speed cut-off entirely on many KT firmwares** — this is the classic "KT speed hack" that predates all the parameter-menu discussion.

### Decoding an assist level, minimal sniffer

```python
# Tap TX(display→controller) with a USB-TTL at 9600 8N1
import serial
ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
while True:
    buf = ser.read(16)
    i = buf.find(b'\x42\x54\x51')
    if i >= 0 and len(buf) >= i+9:
        f = buf[i:i+9]
        assist = f[3]
        maxspd = f[6]
        print(f"assist={assist}  max_speed_byte={maxspd:02x}")
```

# 4. Firmware

## 4.1 OSEC — stancecoke/BMSBattery_S_controllers_firmware

"OSEC: Open Source E-Bike Controller in a Windows toolchain for a STM8." C 95.9 %, Java 4 % (the Java part is the **configuration tool that writes the parameter block into EEPROM over the same UART**).

Features (from the repo README):
- Simplified FOC (needs the phase-current sensor; ZWS boards must disable it)
- Torque sensor support, recuperation via analog "thumb brake" or brake switch
- Start-up support in torque mode, pushing aid, block commutation during start-up
- **Displays:** Kunteng LCD3 / LCD5 (*C/P parameters mapped differently*), BluOsec App as display/trip monitor/on-the-fly config, Kingmeter J-LCD
- Toolchain: SDCC + `STVP_CmdLine.exe` invoked from `start_compiling.bat` / `write_optionbytes.bat`

Known hardware caveat from the wiki FAQ: on a ZWS board you must tick **"Disable Interpolation"**, and the motor then runs at reduced efficiency ("some energy will be wasted as heat"). Phase-current-sensor retrofits are possible but require a logic-level amperage value for the sensor.

## 4.2 casainho KT-LCD3 flexible OSF (2017–2018)

Display-side firmware: replaced the LCD3's own MCU firmware to add trip computer, config menus, and eventually a full parameter editor. Ancestor of the TSDZ2 OSF — the same author, same frame discipline, same SDCC/STM8 toolchain. Its Endless Sphere thread (`kt-lcd3-firmware-flexible-opensource-firmware-for-kunteng-kt-lcd3.94070`) is the primary community record for the protocol.

# 5. Hardware Details

- **PCB:** 2-layer, aluminium-backed in S12S (MOSFETs on the aluminium substrate, as VOTOL also does). S06S is FR4.
- **Power stage:** 6 (S06S) or 12 (S12S) N-channel MOSFETs, 60–75 V class, controlled by 3 half-bridges with bootstrap high-side drive.
- **Shunt:** single DC-link shunt feeding an op-amp into ADC — the reason OSEC's FOC is "simplified" on 6-FET boards.
- **Sensors:** 3 hall inputs with pull-ups (open-collector compatible), 0–5 V throttle, PAS 3-wire, 2-wire brake switch (active LOW), NTC temp input.
- **Display interface:** 4-pin JST-SM: +Vbatt, GND, TX, RX. TX/RX are TTL 5 V, **not** RS-232.
- **Anti-theft / ignition:** the display's blue wire gates controller power; no crypto, no key.

# 6. MCU & Chipset

**STM8S105** (S06S/6-FET) — same part family as the TSDZ2, 32 KB flash / 2 KB RAM / 1 KB EEPROM, SWIM debug via the display connector or a dedicated 4-pin SWIM pad on the PCB. **STM8S207** (S12S/12-FET) — 128 KB flash / 6 KB RAM, same STM8 core, which is what lets S12S run the fuller OSEC build.

Programming interface: **SWIM on the display connector's spare pins or a 4-pin header silk-screened `SWIM/VCC/GND/RST`.** Unlike the TSDZ2 there is usually no hidden-header trick needed — the boards are open and serviceable.

# 7. Debug & Extraction

```bash
# Read the stock controller firmware over SWIM with an ST-Link clone
stm8flash -c stlinkv2 -p stm8s105c6 -r kt36_stock_flash.bin
stm8flash -c stlinkv2 -p stm8s105c6 -r kt36_stock_eeprom.bin -s eeprom

# S12S uses the S207
stm8flash -c stlinkv2 -p stm8s208rb -r s12s_flash.bin
```

```bash
# OSEC build (Windows toolchain; run under Wine on Linux)
git clone https://github.com/stancecoke/BMSBattery_S_controllers_firmware
cd BMSBattery_S_controllers_firmware
# Edit start_compiling.bat line 1 to point at
#   C:\Program Files (x86)\STMicroelectronics\st_toolset\stvp\STVP_CmdLine.exe
# and confirm SDCC auto-path was set during SDCC install.
./start_compiling.bat
```

OSEC writes both **flash** and **option bytes**; `write_optionbytes.bat` is a separate step and is required — skipping it produces a controller that builds fine and behaves erratically. The Java config tool then writes the parameter block to EEPROM **through the UART** (controller must be powered and connected to the tool's serial port), so EEPROM is not programmed over SWIM in normal OSEC workflow.

**UART-only path (no SWIM at all):** the display bus is bidirectional and the controller exposes its parameter block on it. A USB-TTL adapter plus the Java tool (or a hand-rolled frame writer) can rewrite P1–P5 and the assist table without ever opening the case. This is the lowest-risk extraction route and the one to try first on a board you cannot identify.

# 8. Speed Limiter Derestriction

Three layers again, cheapest first.

## 8.1 Display parameter block (no flashing)

KT displays expose **P-parameters** (protection/limits) and **C-parameters** (configuration). Enter with a long-press of `+`/`-` or by holding the two arrow keys at power-on, depending on model. The ones that matter:

| Param | Typical meaning | Derestriction relevance |
|---|---|---|
| **P1** | Motor phase/wheel ratio — **must match the motor's magnet count × reduction** | Wrong P1 gives a wrong speed reading and therefore a wrong effective cut-off; this is the most common "my speedo lies" fault |
| **P2** | Speed sensor magnet count (1 or 2 per wheel rev) | Directly halves/doubles reported speed |
| P3 | Voltage/power profile or wheel circumference depending on model | Affects cut-off thresholds |
| P4 | Throttle/PAS behaviour (throttle-always-on vs PAS-gated) | Unlocks throttle-only riding |
| P5 | Assist / current limit profile per level | Power tuning |
| P16 | Auto-cruise / ODO reset | — |
| C1..C14 | Bar count, backlight, units, password, motor type, **speed limit** on some models | Where the km/h cap actually lives on LCD5/LCD7 |

`P1` is the single most-abused parameter: it scales the controller's wheel-speed computation. Setting P1 and P2 so the reported speed under-reads is the "legal-looking" derestriction; setting max-speed to its unlimited value in C-params is the honest one.

## 8.2 Frame spoofing

Send display→controller frames with the max-speed byte = `0x00` (unlimited on most builds). This bypasses the display entirely; the controller has no second opinion.

## 8.3 OSEC

With OSEC flashed, the speed cap is an EEPROM parameter written by the Java tool, with no artificial floor and no "14 km/h minimum" nonsense. Assist levels, current limits and the assist table are all user-space.

**Physical ceiling:** 6-FET 60 V MOSFETs and the single shunt are the real limit. Pushing 750 W+ through an S06S thermally kills the FETs on a long climb regardless of firmware.

# 9. Throttle & Power Tuning

OSEC exposes: accel ramp, throttle dead-zone (low/high), per-level current %, PAS multiplier, torque-sensor multiplier, and a recuperation ("thumb brake") analog input. The shunt-derived current reading is the reference for all of them — if the shunt op-amp gain is mis-declared in config, every current limit is wrong in the same direction.

Throttle wiring: 0–5 V (or 1–4 V with dead zones), red +5 V, black GND, green signal. Hall throttles (SS49E) and potentiometer throttles are both supported; a pot throttle on a 5 V rail will sag the MCU reference if it is a low-value pot — use ≥10 kΩ.

# 10. BMS & Charger Handshake Elimination

**Nothing to eliminate — same as TSDZ2.** KT controllers are voltage-only devices:

- No BMS data line exists on a KT harness. The battery connector is two wires.
- No charger handshake. Charging is out-of-band through the pack's own BMS.
- The controller's "intelligent" battery behaviours are just **voltage thresholds**: overvoltage stop, low-voltage progressive cutback, hard low-voltage stop. All configurable in P/C params or OSEC's EEPROM block.

The only system-level "handshake" in a KT bike is the **display's blue-wire controller-enable**, and bridging it to +Vbatt removes even that. That is as good as it gets for third-party power.

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | 24 V / 36 V / 48 V nominal (S06S is typically 36/48 V; check cap rating before 52 V) |
| Continuous current | ≥ 15 A (S06S), ≥ 25 A (S12S) |
| Chemistry | Li-ion NMC, LiFePO4 (adjust thresholds) |
| Connector | XT60 / XT90 / Anderson — **2 wires, no data** |

Any pack with a working BMS and adequate continuous rating works. There is no protocol to satisfy, no proprietary connector with data pins, and no firmware that checks pack identity.

# 12. Third-Party Charger Support

Same as TSDZ2: charger connects to the pack, never the controller. Requirements are the pack's CC/CV voltage, an appropriate current, and matching polarity. Because the controller is not in the charge path, **any charger matched to the pack works**, and a generic 13S 54.6 V charger charges any 13S pack on the bike.

# 13. Full Install & Use Manual

## 13.1 Identify the board

Look for the FET count, the silk-screened model (`S06S`, `KT36/48 SVP`, `ZWS`), and whether a phase-current sensor is present near the phase outputs. **ZWS → no true FOC.** Photograph both sides before touching anything.

## 13.2 Backup

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_flash.bin
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_eeprom.bin -s eeprom
sha256sum stock_*.bin
```

## 13.3 Build OSEC

```bash
git clone https://github.com/stancecoke/BMSBattery_S_controllers_firmware
cd BMSBattery_S_controllers_firmware
# 1. install SDCC (with "add to PATH" ticked) and STVP
# 2. edit start_compiling.bat line 1 → path to STVP_CmdLine.exe
./start_compiling.bat
./write_optionbytes.bat          # DO NOT SKIP
```

## 13.4 Configure

Launch the Java config tool (repo `tools/`), connect a USB-TTL to the display connector's TX/RX with the controller powered, select the display model (**LCD3 vs LCD5 map C/P differently**), and write the parameter block. Set P1 from the actual motor: magnets × reduction. Set wheel circumference. Set current limits from the shunt rating.

## 13.5 First run

1. With the display connected, power on. Confirm the config tool's values read back.
2. If the motor only growls and draws current: **wrong hall/phase combination**. There are 36 permutations; only one works. Rotate phase pairs systematically.
3. If it still won't start: adjust *Motor specific angle* in ±5° steps, both directions.
4. Verify the brake switch cuts assist. Verify the throttle dead zone.
5. Only then ride.

## 13.6 Rollback

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -w stock_flash.bin
stm8flash -c stlinkv2 -p stm8s105c6 -w stock_eeprom.bin -s eeprom
```

# 14. Tools & Software

| Tool | Role |
|---|---|
| **stm8flash** | Linux/Mac SWIM flasher |
| **STVP / STVP_CmdLine** | OSEC build pipeline writes through this |
| **SDCC** | C compiler for STM8 |
| **OSEC Java config tool** | Writes the EEPROM parameter block over UART |
| **BluOsec Android app** | On-the-fly display/config over Bluetooth |
| **USB-TTL (CH340/CP2102/FT232)** | Sniff and spoof the 9600 8N1 display bus |
| **KT-LCD3 OSF (casainho)** | Display-side alternative firmware |
| **PulseView + sigrok** | Decode UART frames without writing a parser |

# 15. ASCII Diagrams

## 15.1 OSEC parameter flow

```
 [Java config tool] ──UART 9600──► [STM8 EEPROM block] ──► controller reads at boot
        │                                     │
        └── also reachable without SWIM ──────┘
                         (this is why KT is "hackable via UART")
```

## 15.2 Frame anatomy

```
CTRL → LCD (10 Hz)
┌────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┐
│0x42│0x54│0x51│0xA8│0x3D│SPD │SPD │CUR │VLT │FLG │ERR │TMP │SPDx│SUM │
└────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┘
  1    2    3    4    5    6    7    8    9   10   11   12   13   14

LCD → CTRL (10 Hz)
┌────┬────┬────┬────┬────┬────┬────┬────┬────┐
│0x42│0x54│0x51│ASSIST│LGT│WHL │MAX │THR │SUM │
└────┴────┴────┴──────┴───┴────┴────┴────┴────┘
  1    2    3    4      5   6    7    8    9
                    │          ▲
                    │          └─ 0x00 = unlimited on most builds
                    └─ 0xFF = walk mode
```

## 15.3 Why the display is the root of trust

```
      ┌─────────────┐   the controller asks the display:
      │  KT-LCD5    │   "what is assist level? what is max speed?"
      │             │   ─────────────────────────────────────►
      │  TRUSTED    │
      └─────────────┘   replace it with a $4 MCU and you ARE the policy
```

# 16. References

1. `https://github.com/stancecoke/BMSBattery_S_controllers_firmware` — OSEC firmware, 151★, 541 commits.
2. `https://raw.githubusercontent.com/wiki/stancecoke/BMSBattery_S_controllers_firmware/Home.md` — FAQ: ZWS has no phase-current sensor; bridge red→blue to run without a display.
3. `https://github.com/stancecoke/BMSBattery_S_controllers_firmware/wiki` — chapters 01–05, hardware → BluOsec app.
4. `https://endless-sphere.com/forums/viewtopic.php?f=30&t=87870` — OSEC support thread.
5. `https://endless-sphere.com/sphere/threads/kt-lcd3-firmware-flexible-opensource-firmware-for-kunteng-kt-lcd3.94070` — casainho KT-LCD3 OSF.
6. `https://www.pedelecforum.de/wiki/doku.php?id=elektrotechnik:open_source_firmware_fuer_sxxs_ktxx_-controller` — German OSEC wiki/tutorial.
7. `https://www.pedelecforum.de/forum/index.php?threads/custom-rom-f%C3%BCr-kunteng-s06s-kt36-controller.50061/` — original S06S custom ROM thread.
8. `https://github.com/stancecoke/BMSBattery_S_controllers_firmware/wiki/04-The-Java-Tool` — the Java configuration tool.
9. `https://github.com/vdudouyt/stm8flash` — SWIM flasher.
10. `https://www.st.com/resource/en/datasheet/stm8s105c6.pdf` — MCU datasheet.
11. `https://endless-sphere.com/forums/viewtopic.php?p=711261#p711261` — hall/phase combination reference.
12. `https://github.com/OpenSource-EBike-firmware/TSDZ2_wiki` — sibling project; same protocol discipline and toolchain.
