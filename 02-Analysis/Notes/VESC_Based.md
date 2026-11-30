---
title: "VESC — Fully Open Motor Controller: Firmware, CAN Bus, Tooling & Configuration"
vendor: Benjamin Vedder / Trampa / community
mcu: STM32F4 (F405/F407), some STM32F3, STM32G4 in HW75x
bus: USB (CDC-ACM), UART (packet protocol), CAN 2.0B 500k, Bluetooth LE
status: active-research
tags: [ebike, firmware, vesc, stm32f4, can, foss]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** VESC (Vedder Electronic Speed Controller) is the one motor controller in this whole study where every piece is open source — firmware, the PC/phone app, the bootloader, and the reference hardware — so in effect "the firmware is the documentation." It runs on an STM32F4 chip and talks over USB, serial, CAN (a robust two-wire vehicle network), and Bluetooth using the same packet protocol on all of them, so a $5 microcontroller can drive it with about 20 lines of code. That makes it the go-to platform for the hackable e-bike world: the old TSDZ2 open-firmware project now points people here, with a small VESC plus an ESP32 chip inside the motor. The big honest point for speed: there's no limiter to "defeat," just a settings field (`Max ERPM`, i.e. a motor-revs cap) you change in VESC Tool — no signature check, no legal-mode lockout — with up to 9 switchable profiles; the real ceiling is heat (transistors and motor windings) and gears on mid-drives. Batteries are also easy: a CAN battery is optional telemetry only, and a plain two-wire pack works as long as you set the voltage cut-off points yourself — no handshake anywhere. The main real-world risk isn't the firmware but clone hardware quality.

**VESC** (Vedder Electronic Speed Controller) is the only controller in this entire study where *every layer is open source*: firmware (`vedderb/bldc`, GPL-3.0), tooling (`vedderb/vesc_tool`, GPL-3.0), bootloader (`vedderb/vesc_bootloader`), and the hardware designs of the reference boards. It runs FOC on STM32F4 with a sensored/sensorless/hall/encoder front end and is used on e-bikes, e-scooters, eMTB, robotics and EUCs.

| Hardware | MCU | Power | Notes |
|---|---|---|---|
| **VESC 4.12** (and clones) | STM32F405RG | 12S/50 A | The ubiquitous reference design; clone quality varies hugely |
| **VESC 6 / 6 Mk III** | STM32F405 | 12S/60 A | Two-motor variants via CAN |
| **VESC 75/300** | STM32F4 | 75 V / 300 A | Bench/large-vehicle |
| **VESC 100/250** | STM32F4 | 100 V | High-voltage |
| **Trampa VESC 6** | STM32F405 | 12S | Retail-grade of the same design |
| **Flipsky / Maytech / MakerX** | F405/F407 clones | varies | **Clone QC is the real risk**, not firmware |
| **VESC 6 EDU** | STM32F4 | 12S | Educational reference board |
| **FSESC / Mini FSESC** | F4 | smaller | Same firmware |

**For e-bike mid-drives, the current community direction is explicitly VESC-based:** the now-frozen TSDZ2 OSF project's own README redirects users to `opensourceebike.github.io` — a small VESC inside (or adjacent to) the motor housing, driven by an **ESP32-C3 running high-level Python firmware** which reads the sensors and commands the VESC. This is already done for Bafang M500, Xiaomi M365 and the Fiido Q1S.

That makes VESC the **successor platform for the entire hackable-e-bike world**, and the only one where "the firmware is the documentation."

# 2. Module Communications Topology

```
                    ┌──────────────────────────────────────────────┐
                    │             VESC (STM32F4)                   │
                    │                                              │
   B+ ─────────────►│  ┌──────────────┐   6×PWM     ┌──────────┐  │
   B− ─────────────►│  │  STM32F405   │────────────►│ 3-phase  │──┼──► MOTOR
                    │  │   FOC @ 20-40kHz           │  bridge  │  │
                    │  └──┬──┬───┬────┘             └────┬─────┘  │
                    │     │  │   │        phase current ▲  │        │
                    │  USB  UART CAN       shunts ×3 ────┘  │        │
                    └─────┼───┼───┼────────────────────────┼───────┘
                          │   │   │
        ┌─────────────────▼┐ ┌▼───┴──────────────┐ ┌──────▼───────┐
        │ VESC Tool (PC)   │ │ Display / BMS /   │ │ Hall / Encoder│
        │ USB CDC-ACM      │ │ second VESC (CAN) │ │ Throttle 0-5V │
        └──────────────────┘ └───────────────────┘ │ Brake analog  │
                                                    │ NTC temp      │
                                                    └───────────────┘
```

Key structural point: **USB, UART and CAN all speak the same `PACKET_` command protocol.** A CAN frame is literally `[packet_id << 8 | controller_id]` in the extended ID plus a serialised command payload. That means anything you can do over USB from VESC Tool you can do over CAN from a microcontroller with a 20-line implementation.

# 3. Bus Protocols

## 3.1 CAN — 500 kbit/s default, extended frames

From `comm/comm_can.c` (vedderb/bldc): bit timing is configured for **500 kBaud** by default:

```c
static CANConfig cancfg = {
        CAN_MCR_ABOM | CAN_MCR_AWUM | CAN_MCR_TXFP,
        CAN_BTR_SJW(3) | CAN_BTR_TS2(2) |
        CAN_BTR_TS1(9) | CAN_BTR_BRP(5)
};
```

The clock is 42 MHz and the code documents the formula:

```
baud = 42000000 / ((brp + 1) * (ts1 + ts2 + 3))
```

Supported rates, from `comm_can_kbits_to_baud()`: 10, 20, 50, 75, 100, 125, 250, **500 (default)**, 1000 kbit/s. You can change it at runtime over the bus itself via `CAN_PACKET_UPDATE_BAUD` (`[kbits:int16][delay:int16]`), which is how VESC Tool retunes a live bus.

**Extended-ID layout:**

```
 28        24 23        16 15         8 7          0
┌────────────┬────────────┬────────────┬────────────┐
│  (unused)  │ PACKET_ID  │ CONTROLLER │  (unused)  │
│            │  (8 bit)   │    ID      │            │
└────────────┴────────────┴────────────┴────────────┘
 eid = (packet_id << 8) | controller_id
```

Confirmed in the decode path: `CAN_PACKET_ID cmd = eid >> 8;`

## 3.2 Packet IDs (verbatim enum from `datatypes.h`)

| ID | Name | Direction |
|---|---|---|
| 0 | `CAN_PACKET_SET_DUTY` | to motor |
| 1 | `CAN_PACKET_SET_CURRENT` | to motor |
| 2 | `CAN_PACKET_SET_CURRENT_BRAKE` | to motor |
| 3 | `CAN_PACKET_SET_RPM` | to motor |
| 4 | `CAN_PACKET_SET_POS` | to motor |
| 5 | `CAN_PACKET_FILL_RX_BUFFER` | to motor |
| 6 | `CAN_PACKET_FILL_RX_BUFFER_LONG` | to motor |
| 7 | `CAN_PACKET_PROCESS_RX_BUFFER` | to motor |
| 8 | `CAN_PACKET_PROCESS_SHORT_BUFFER` | to motor |
| **9** | **`CAN_PACKET_STATUS`** | **from motor (1 kHz)** |
| 10 | `CAN_PACKET_SET_CURRENT_REL` | to motor |
| 11 | `CAN_PACKET_SET_CURRENT_BRAKE_REL` | to motor |
| 12 | `CAN_PACKET_SET_CURRENT_HANDBRAKE` | to motor |
| 13 | `CAN_PACKET_SET_CURRENT_HANDBRAKE_REL` | to motor |
| 14 | `CAN_PACKET_STATUS_2` | from motor |
| 15 | `CAN_PACKET_STATUS_3` | from motor |
| 16 | `CAN_PACKET_STATUS_4` | from motor |
| 17 | `CAN_PACKET_PING` | either |
| 18 | `CAN_PACKET_PONG` | either |
| 19 | `CAN_PACKET_DETECT_APPLY_ALL_FOC` | to motor |
| 20 | `CAN_PACKET_DETECT_APPLY_ALL_FOC_RES` | from motor |
| 21 | `CAN_PACKET_CONF_CURRENT_LIMITS` | to motor |
| 22 | `CAN_PACKET_CONF_STORE_CURRENT_LIMITS` | to motor |
| 23 | `CAN_PACKET_CONF_CURRENT_LIMITS_IN` | to motor |
| 24 | `CAN_PACKET_CONF_STORE_CURRENT_LIMITS_IN` | to motor |
| 25 | `CAN_PACKET_CONF_FOC_ERPMS` | to motor |
| 26 | `CAN_PACKET_CONF_STORE_FOC_ERPMS` | to motor |
| 27 | `CAN_PACKET_STATUS_5` | from motor |
| 28 | `CAN_PACKET_POLL_TS5700N8501_STATUS` | either |
| 29 | `CAN_PACKET_CONF_BATTERY_CUT` | to motor |
| 30 | `CAN_PACKET_CONF_STORE_BATTERY_CUT` | to motor |
| 31 | `CAN_PACKET_SHUTDOWN` | to motor |
| 32–37 | `IO_BOARD_ADC_1_TO_4` … `IO_BOARD_SET_OUTPUT_PWM` | IO board |
| 38 | `CAN_PACKET_BMS_V_TOT` | from BMS |
| 39 | `CAN_PACKET_BMS_I` | from BMS |
| 40 | `CAN_PACKET_BMS_AH_WH` | from BMS |
| 41 | `CAN_PACKET_BMS_V_CELL` | from BMS |
| 42 | `CAN_PACKET_BMS_BAL` | from BMS |
| 43 | `CAN_PACKET_BMS_TEMPS` | from BMS |
| 44 | `CAN_PACKET_BMS_HUM` | from BMS |
| 45 | `CAN_PACKET_BMS_SOC_SOH_TEMP_STAT` | from BMS |
| 46 | `CAN_PACKET_PSW_STAT` | power switch |
| 47 | `CAN_PACKET_PSW_SWITCH` | power switch |
| 48 | `CAN_PACKET_BMS_HW_DATA_1` … | from BMS |

**Note the BMS packets 38–48.** Unlike the KT/TSDZ2 world, VESC *has* a battery-management vocabulary — but it is **optional telemetry**, not an authentication handshake. The motor runs on voltage alone if no BMS is present.

## 3.3 `CAN_PACKET_STATUS` (ID 9) — the 1 kHz telemetry frame

8 bytes, big-endian, scaled:

```
┌────────┬────────┬────────┬────────┬────────┐
│ RPM    │ CUR    │ DUTY   │ ERPM   │        │
│ int32  │ int16  │ int16  │ int32  │        │
│ /1     │ /10    │ /1000  │ /1     │        │
└────────┴────────┴────────┴────────┴────────┘
 byte 0-3  byte 4-5 byte 6-7  byte 8-11   (12-byte variant with VESC 6)
```

```python
import struct
def decode_status(data):
    rpm     = struct.unpack(">i", data[0:4])[0]
    current = struct.unpack(">h", data[4:6])[0] / 10.0
    duty    = struct.unpack(">h", data[6:8])[0] / 1000.0
    erpm    = struct.unpack(">i", data[8:12])[0] if len(data) >= 12 else None
    return dict(rpm=rpm, current_a=current, duty=duty, erpm=erpm)
```

## 3.4 Sending commands from a microcontroller

```python
# SET_CURRENT (packet 1) to controller 0 — payload is int32, current × 1e5
def can_set_current(can, current_a, controller_id=0):
    eid = (1 << 8) | controller_id
    val = int(current_a * 100000)
    can.send(eid, struct.pack(">i", val), extended=True)

# SET_DUTY (packet 0) — int32, duty × 1e5 (0.5 = 50%)
def can_set_duty(can, duty, controller_id=0):
    eid = (0 << 8) | controller_id
    can.send(eid, struct.pack(">i", int(duty * 100000)), extended=True)
```

That is the *entire* "CAN interface" for basic control: two functions. This is why VESC is the correct answer for anyone building custom e-bike electronics.

## 3.5 USB / UART

USB is CDC-ACM, so it appears as `/dev/ttyACM0`. UART is 115200 8N1 by default on the servo/comm header. Both carry the **same packet protocol** (`comm/packet.c`): frames begin `0x02` (short) or `0x03` (long), then a length, then a big-endian 16-bit payload length, payload, 16-bit CRC-16/XMODEM, and a trailing `0x03`. This is trivially scriptable:

```bash
# Read the firmware version over the USB port without VESC Tool
pip install pyvesc
python - <<'EOF'
import pyvesc
from pyvesc import VESC
# firmware/hardware identity, then motor config read
EOF
```

# 4. Firmware

| Repo | Contents |
|---|---|
| `github.com/vedderb/bldc` | Motor controller firmware (GPL-3.0). `motor/`, `comm/`, `applications/`, `hwconf/` |
| `github.com/vedderb/vesc_tool` | Desktop/mobile configuration tool (Qt QML + C++) |
| `github.com/vedderb/vesc_bootloader` | Bootloader — **this is what makes field updates safe** |
| `github.com/vedderb/vesc_pkg` | LispBM package system |
| `github.com/vedderb/vesc_express` | Express/hardware side |
| `github.com/vedderb/vesc_canbus` | CAN reference code |
| `github.com/vedderb/bldc-hardware` | Reference schematic/layout |

**Trademark note from the README:** "VESC is a registered trademark of Benjamin Vedder." The README explicitly discourages forks that ship self-built binaries with the VESC name, and encourages contributing back. Legally you may fork the GPL source and remove the branding; you may not ship VESC-branded binaries from a non-official channel. Relevant if you plan to sell a product.

**Why it matters technically:** the firmware is the spec. `hwconf/` contains, per board, the exact pin map, shunt resistance, voltage divider ratio, and gate-driver config. Extracting a clone's *real* hardware parameters is a `diff` against a known `hwconf` file, not a reverse-engineering project.

**LispBM / `vesc_pkg`:** modern firmware embeds a Lisp interpreter, so you can program the controller (throttle curves, custom shutdown, CAN-side logic) without a toolchain. This is the single most underrated feature — it makes VESC effectively a programmable platform, not a fixed controller.

# 5. Hardware Details

- **PCB:** 4-layer, 2 oz copper, MOSFETs on a heavy copper pour with thermal vias to an aluminium interface. The 4.12 clone ecosystem varies from excellent to lethal (mismatched FETs, no snubbers, undersized shunts).
- **Power stage:** 6 × N-channel MOSFETs, IRF/IRFB or equivalent, with dedicated gate drivers and **three phase shunts** for real FOC (three-shunt current sensing, unlike the TSDZ2/KT's single DC shunt).
- **MCU:** STM32F405RG (1 MB flash, 192 KB RAM, 168 MHz) typically; F407 on some boards.
- **Sensing:** 3× phase current shunt + amplifier, battery voltage divider, 2× NTC (motor + FET), hall inputs with pull-ups, quadrature/SPI encoder header, ADC throttle/brake.
- **Comms:** USB-C or micro-USB, CAN transceiver, UART header, optional BLE nRF module header.
- **Power switch:** separate `PSW` (power switch) board option on CAN — see packets 46/47.

# 6. MCU & Chipset

**STM32F405RG** — ARM Cortex-M4F at 168 MHz, 1 MB flash, 192 KB SRAM, single-precision FPU, 3× 12-bit ADC (up to 2.4 MSPS in interleaved dual-triple mode), 2× CAN (bxCAN), USB OTG FS, advanced timers TIM1/TIM8 for complementary PWM with dead-time insertion.

The FPU is the reason FOC fits in real-time: the Clarke/Park transforms and the current PI loops run at 20–40 kHz and must complete inside one PWM period.

FOC loop budget at 30 kHz = 33 µs per cycle; the FOC math plus SVPWM on an M4F at 168 MHz leaves headroom for the observer and ADC reads.

Some newer boards use **STM32F3** (cheaper, analog-heavy) or **STM32G4** (170 MHz, mathematical accelerators) — the `hwconf/` file tells you which, and the firmware picks the correct HAL via `conf_general.h`.

# 7. Debug & Extraction

## 7.1 Firmware version and faults over USB

```bash
ls /dev/ttyACM*                    # VESC enumerates as CDC-ACM
# In VESC Tool: Connection → Serial → select port → Connect
```

Fault memory, real-time data (duty, current, erpm, temps, MOSFET temp, Ah/Wh counters) and the **RT data log** are all readable live. Enable "Sampling" and export CSV for bench analysis.

## 7.2 SWD debug (STM32F4)

The MCU has a standard 4-wire SWD header (`3V3 / SWDIO / SWCLK / GND`, plus NRST on some boards). This is the route for live debugging with GDB and for recovering a bricked bootloader:

```bash
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg
# then, in another shell:
arm-none-eabi-gdb build/vesc.elf
(gdb) target extended-remote :3333
(gdb) monitor reset halt
(gdb) bt
```

Because the bootloader is separate and reflashable over SWD, a bad firmware flash is recoverable. **A bad bootloader flash is only recoverable via SWD** — and clone boards sometimes ship with a custom bootloader, in which case back it up before touching it.

## 7.3 Reading the flash

```bash
# Dump full 1 MB over SWD
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg \
  -c "init; reset halt; dump_image vesc_flash.bin 0x08000000 0x100000; shutdown"

# Compare against a known-good build for the same hwconf
cmp <(arm-none-eabi-objcopy -O binary build/vesc.bin) vesc_flash.bin && echo MATCH
```

## 7.4 Firmware update

VESC Tool handles this: Firmware → "VESC_default.bin" → select the correct `hwconf` target → Flash. Over CAN you can also flash a *remote* VESC from a connected one, which is how two-motor builds are updated from one USB cable.

# 8. Speed Limiter Derestriction

**There is no limiter to defeat — there is a config field.**

In VESC Tool, `Motor Settings → Additional Info` and `Motor Settings → General → RPM / ERPM limits` plus `App Settings → General → Max ERPM` define the cap. The e-bike-specific `app_ebike` profile adds a speed (km/h) limit derived from wheel circumference and pole pairs. All are **user-space, unsigned fields**, and there is no legal-mode lockout, no region detection, and no firmware signature check.

```
VESC Tool → Motor Settings → FOC
   Speed measurement: pole pairs, wheel diameter
VESC Tool → App Settings → General
   Max ERPM (e.g. 100000 = effectively unlimited)
VESC Tool → Motor Settings → General → Current
   Motor Current Max / Max Brake Current
```

`Max ERPM` is the actual authority. At 14 poles (7 pole pairs) on a direct-drive hub, ERPM ≈ 7 × RPM; a 45 km/h cap on a 26" wheel is ~430 RPM ≈ 3000 ERPM. Set `Max ERPM` to 100000 and only back-EMF and thermal limits remain.

**Physical ceiling:** MOSFET temperature, motor winding temperature, and — on mid-drives — the gearbox. VESC will happily deliver current until the FETs desolder. Watch `Mosfet temp` in RT data and set `Temperature → Acceleration / Current Limit Start` conservatively on a first run.

# 9. Throttle & Power Tuning

VESC's tuning surface is deeper than any other controller here:

| Section | What you set |
|---|---|
| **App Settings → General** | `App to Use` = `PPM and UART` / `ADC` / `CAN` / `Nunchuk` — **you choose the throttle topology** |
| **App Settings → ADC** | throttle voltage range (e.g. 1.0–4.0 V), top/bottom dead zones, **`Throttle Curve Mode` (linear / exponential / natural / polynomial / custom)**, ramp time constant |
| **App Settings → PPM** | pulse range in µs, centre, `Throttle Expo`, `PID`-style ramping |
| **Motor Settings → Current** | `Motor Current Max`, `Motor Current Max Brake`, `Battery Current Max`, `Battery Current Max Regen`, absolute max |
| **Motor Settings → FOC** | observer gain, `Current KP/KI`, `Flux linkage`, `Motor inductance`, hall table, `Sensor Mode` (sensorless / hall / encoder / hybrid) |
| **Motor Settings → Temperature** | `Current Limit Start / End` for FET and motor NTC |
| **Profiles** | up to 9 selectable profiles, switchable over CAN or a hardware switch — **legal map / off-road map on a toggle** |

The custom throttle curve is the standout: it lets you build a soft, legal-feeling low end and a full-power top end without touching the current limits. Combined with profiles, you can ship a bike that behaves differently depending on which profile is selected, with zero reflashing.

# 10. BMS & Charger Handshake Elimination

VESC is the **only** controller in this study with a native BMS vocabulary — and the crucial fact is that it is **optional**.

- Packets 38–48 (`BMS_V_TOT`, `BMS_V_CELL`, `BMS_TEMPS`, `BMS_SOC_SOH_TEMP_STAT`, `BMS_HW_DATA_*`) let a VESC display or log cell-level data **if a CAN-capable BMS is present**. `CAN_PACKET_POLL_TS5700N8501_STATUS` (28) is a poll for a specific BMS chip family.
- **Nothing in the motor-side control path requires these packets.** With no BMS on the bus, VESC runs on the battery-voltage divider alone and enforces `Battery Voltage Cut Start / Cut End` (settable, and settable *over CAN* via packets 29/30 — `CAN_PACKET_CONF_BATTERY_CUT`).
- Charging is entirely out-of-band, same as TSDZ2 and KT. The VESC has no charge port and no idea a charger exists.

So: a VESC bike with a plain 2-wire pack behaves exactly like a TSDZ2 bike. Adding a CAN BMS is an *upgrade* (SOC, per-cell limits, logging), never a prerequisite. To eliminate any BMS dependency:

1. Leave `App Settings → General → CAN Status Messages` on but ignore incoming BMS frames.
2. Set `Motor Settings → General → Voltage → Battery Voltage Cut Start/End` manually for your chemistry (e.g. 3.3 V/cell and 3.0 V/cell).
3. Do not enable any "BMS" app mode; it is not required for operation.

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | hardware-dependent: 4.12/6 = 12S (50.4 V), 75/300 = 75 V, 100/250 = 100 V |
| Current | per-board; `Battery Current Max` is a config field |
| Chemistry | anything — set the voltage cut points per cell |
| Connector | XT60/XT90/QS8/AS150 — **2 wires** unless you intentionally add a CAN BMS |
| Data | optional CAN BMS only |

Because the voltage cut points are first-class config, VESC is *better* at third-party packs than any OEM system: you tell it the exact per-cell limits and it obeys. No pack-identity check exists anywhere in the codebase.

# 12. Third-Party Charger Support

Not in the loop. Same CC/CV-to-the-pack model as TSDZ2 and KT. The only VESC-specific consideration is **regen into the pack**: if you enable regen braking, the pack must accept charge current at the regen limit, and `Battery Current Max Regen` (plus `Battery Voltage Cut Start`) must be set so regen tapers before overvoltage. Chargers themselves remain generic.

# 13. Full Install & Use Manual

## 13.1 Bench bring-up (do this before the bike)

```
1. Power from a current-limited PSU (e.g. 30 V, 2 A limit). NOT a battery.
2. USB to PC, launch VESC Tool.
3. Connection → Serial → /dev/ttyACM0 → Connect. Firmware tab confirms version.
4. Motor Settings → General → FOC → "Detect All FOC Parameters" (wizard).
5. It runs: resistance, inductance, flux linkage, hall table. Motor must be free to spin slightly.
6. Save. Disconnect PSU.
```

```bash
# Equivalent from the CLI over USB with pyvesc / vesc_tool headless
python3 -m vesc_tool --help
# or script it:
pip install pyvesc
python3 - <<'EOF'
import pyvesc
from pyvesc.messages import GetVersion
# connect, request firmware version, print
EOF
```

## 13.2 Configuration

```
Motor Settings → General
  Motor Type: FOC
  Currents: Motor Max (A), Battery Max (A), Brake (A), Regen (A)
  Voltage: Cut Start / Cut End per your pack
Motor Settings → FOC
  Sensor mode (Hall / sensorless / encoder)
  Observer gain and current PI (leave default unless advised)
App Settings → General
  App to Use = PPM and UART  (or ADC for a hall throttle)
  CAN ID = 0 (or 1,2,… for multi-motor)
App Settings → ADC
  Voltage range, dead zones, throttle curve
App Settings → General
  Max ERPM  ← the speed limit
Profiles
  Save Profile 1 = legal map, Profile 2 = off-road map
```

Write configuration: **`Write Motor Configuration` and `Write App Configuration` are two separate buttons.** A very common failure is writing motor settings and wondering why the throttle still does nothing — the app config was never written.

## 13.3 First ride

1. Current-limited supply still connected? No — switch to the pack, but keep `Motor Current Max` at ~30 % for the first ride.
2. Verify: throttle response, brake cut-off (analog brake must be configured in ADC/`ADC → Brake`), regen direction, temperature rise.
3. Read RT data live; watch `Mosfet temp` and `Motor temp`.
4. Raise limits only after a full thermal cycle on the intended terrain.

## 13.4 CAN multi-motor

```python
# Two VESCs on one 500k bus, IDs 0 and 1.
# Send identical SET_CURRENT to both:
for cid in (0, 1):
    eid = (1 << 8) | cid
    can.send(eid, struct.pack(">i", int(20.0 * 100000)), extended=True)
```

Set `App Settings → General → CAN ID` uniquely, enable `CAN Status Messages` on both, and either drive both from a host MCU (as above) or use VESC's "CAN forwarding" to have one act as master.

# 14. Tools & Software

| Tool | Role |
|---|---|
| **VESC Tool** (Win/Linux/Mac/Android/iOS) | Official GUI config, firmware flashing, RT data, logs |
| **`vedderb/vesc_tool`** | Tool source (Qt/QML + C++) |
| **`vedderb/bldc`** | Firmware source, GPL-3.0 |
| **`vedderb/vesc_bootloader`** | Bootloader source |
| **`vesc-project.com`** | Stable + dev binaries with matching firmware bundles |
| **ARM GCC** (`arm-none-eabi-gcc`) | Toolchain for building firmware |
| **OpenOCD + ST-Link** | SWD debug and recovery |
| **`pyvesc`** | Python bindings for the packet protocol |
| **LispBM / `vesc_pkg`** | On-controller scripting without a toolchain |
| **`vesc_canbus`** | CAN reference implementation |
| **`bldc-hardware`** | Reference schematic/layout |
| **candleLight / SocketCAN** | Cheap CAN dongle + Linux CAN stack for sniffing |
| **`opensourceebike.github.io`** | ESP32-C3 + VESC e-bike application layer |

# 15. ASCII Diagrams

## 15.1 Complete comms matrix

```
                       ┌──────────────┐
                       │   VESC Tool  │
                       └──────┬───────┘
                        USB CDC-ACM (packet protocol)
                              │
   ┌──────────────┐    ┌──────▼───────┐   UART 115200   ┌────────────┐
   │ Host MCU     │◄──►│  STM32F405   │◄───────────────►│ Display /  │
   │ (ESP32-C3)   │CAN │   FOC core   │                 │ BLE module │
   └──────┬───────┘    └──────┬───────┘                 └────────────┘
          │                   │
          └─── 500k CAN ──────┴──── second VESC / BMS (optional)
                (eid = packet_id<<8 | controller_id)
```

## 15.2 Packet frame over CAN

```
 28        24 23       16 15        8 7         0
┌────────────┬───────────┬───────────┬──────────┐
│   unused   │PACKET_ID  │CONTROLLER │  unused  │
│            │  (0..48+) │   ID      │          │
└────────────┴───────────┴───────────┴──────────┘
                    eid = (id << 8) | ctrl

  STATUS (9) payload, 8 bytes:  rpm int32 | cur int16/10 | duty int16/1000
  SET_CURRENT (1):               int32 current × 1e5
  SET_DUTY (0):                  int32 duty   × 1e5
```

## 15.3 The BMS boundary — why VESC still needs no handshake

```
     OPTIONAL UPGRADE                    REQUIRED PATH
  ┌───────────────────┐            ┌────────────────────┐
  │ CAN BMS           │            │  Battery + / −     │
  │ V_TOT, V_CELL,    │            │  (2 wires)         │
  │ TEMPS, SOC/SOH    │            └─────────┬──────────┘
  └────────┬──────────┘                      │
           │ CAN (packets 38..48)            │ voltage divider
           ▼                                 ▼
     ┌─────────────────────────────────────────────┐
     │                 VESC                        │
     │  control loop runs on voltage alone;        │
     │  BMS frames are telemetry, not authorisation│
     └─────────────────────────────────────────────┘
```

# 16. References

1. `https://vesc-project.com/` — official project, binaries with matching firmware.
2. `https://github.com/vedderb/bldc` — firmware source, GPL-3.0.
3. `https://raw.githubusercontent.com/vedderb/bldc/master/README.md` — project/trademark policy.
4. `https://raw.githubusercontent.com/vedderb/bldc/master/comm/comm_can.c` — CAN init, 500k default, `set_timing`, baud formula.
5. `https://raw.githubusercontent.com/vedderb/bldc/master/comm/comm_can.h` — API: `comm_can_set_current`, `comm_can_set_duty`, `comm_can_set_rpm`, `comm_can_conf_battery_cut`, `comm_can_shutdown`, …
6. `https://raw.githubusercontent.com/vedderb/bldc/master/datatypes.h` — `CAN_PACKET_ID` enum, packets 0–48+.
7. `https://raw.githubusercontent.com/vedderb/vesc_tool/master/README.md` — VESC Tool, platforms, trademark.
8. `https://github.com/vedderb/vesc_bootloader` — bootloader source.
9. `https://github.com/vedderb/vesc_pkg` — LispBM package system.
10. `https://github.com/vedderb/vesc_canbus` — CAN reference.
11. `https://github.com/vedderb/bldc-hardware` — reference hardware.
12. `https://opensourceebike.github.io` — ESP32-C3 + VESC e-bike platform (successor to TSDZ2 OSF).
13. `https://raw.githubusercontent.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike/master/README.md` — explicit redirect from TSDZ2 OSF to the VESC approach.
14. `https://github.com/pyvesc/pyvesc` — Python bindings.
