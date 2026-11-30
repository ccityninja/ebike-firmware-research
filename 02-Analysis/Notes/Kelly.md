---
title: Kelly Controls KLS / KBS / KEB — Broadcast CAN, KLS Config & Speed Limits
vendor: Kelly Controls (SinoKelly, Ningbo)
mcu: proprietary 32-bit (KLS series); some 16-bit on KBS
bus: RS-232 (config + Bluetooth dongle), CAN 2.0B / J1939 broadcast (optional or default by model)
status: active-research
tags: [ebike, firmware, kelly, kls, can, j1939]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** Kelly Controls (SinoKelly) makes a range of e-bike and light-EV motor controllers (the KLS, KBS, KEB and related families). The key catch for anyone integrating or derestricting one is that **CAN bus — the two-wire network the controller uses to talk to the dashboard and report status — is a paid extra chosen at order time, not standard**: a KLS-D ordered without it will simply never speak CAN, no matter what the manual says. You configure the controller only over a serial RS-232 cable (plus a USB-serial adapter or Bluetooth dongle), not over CAN, and never over USB the way VESC works. The firmware is closed source with no community port and readout protection on later units, so you don't modify the firmware at all — you tune it through a documented set of editable parameters (max speed, current limits, throttle curve, PID gains) and read what it broadcasts on CAN. Before the motor will even run, you must do a one-time "Identification Angle" setup with the motor, battery and throttle all connected. Speed limits are three parameters (Max Speed in rpm, a forward-speed percentage of that, and an output-frequency ceiling in Hz that Kelly warns you not to raise above 1000); raising them is easy, but on a hub motor the real binding limits are heat and battery voltage. There's no battery "handshake" to defeat — the controller just watches pack voltage and current. **Still unsolved:** the exact proprietary MCU part number is unpublished, and firmware extraction from a protected unit is not considered realistic.

**Kelly Controls (SinoKelly)** is a long-established Ningbo manufacturer of sinusoidal and trapezoidal controllers used across e-bikes, scooters, trikes and light EV conversions. Kelly publishes a genuinely complete **broadcast CAN protocol PDF** — unusual, and the reason Kelly is one of the better documented "generic" families.

| Family | Waveform | Typical use | CAN |
|---|---|---|---|
| **KLS-S / KLS-SPS / KLS-SA** (Cheetah, "light & flexible") | Sinusoidal, FOC | 48–84 V, 12–30 A, up to ~7.5 kW | **Optional** on KLS-S; KLS-D/8080I/IPS include it |
| **KLS-D / KLS-8080I / KLS-8080IPS** | Sinusoidal | bigger vehicles | **Broadcast CAN included by default** |
| **KBS** (trapezoidal, brushless) | 6-step | budget e-bike | Optional CAN 2.0A/J1939 |
| **KEB** | sinusoidal small | compact | Optional |
| **KBL / KHB / KDHE / HPM** | trapezoidal | industrial | **CAN 2.0A (1 Mbps) or J1939 (250 kbps), optional** |
| **KAC** (sine) | sinusoidal | mid | varies |

Model naming: `KLS4812` = KLS family, **48 V**, **12 A**; `KLS7230` = 72 V, 30 A; `KLS8418` = 84 V, 18 A. Suffixes `-S` (standard), `-SPS` (with specific options), `-SA`. The manual's model table (Rev 2.1.2, Feb 2025) lists KLS4812/4818/4830, KLS7212/7218/7230, KLS7240, KLS8412/8418 for `-S/SPS/SA`, and KLS4812/4818, KLS7212/7218, KLS8412/8418 for `-Z/ZPS/ZA`.

**The commercial trap:** CAN is an *order-time check-box* in Kelly's configurator. From Kelly's own FAQ: *"By default, CAN bus is not included in KLS-D controller if customers don't choose the check-box for CAN bus when they place the order. KLS-8080I/IPS controller includes Broadcast CAN bus function by default."* A used Kelly bought without CAN will never speak CAN, regardless of the manual. Verify hardware before designing around it.

# 2. Module Comms Topology

```
               ┌────────────────────────────────────────────────┐
               │            KELLY KLS CONTROLLER                │
               │                                                │
   B+ ────────►│  ┌────────────────┐  6×PWM   ┌────────────┐   │
   B− ────────►│  │  Kelly MCU     │─────────►│ 3-phase    │───┼──► PMSM/BLDC
               │  │  SVPWM + FOC   │          │  bridge    │   │
               │  └──┬──────┬───┬──┘          └─────┬──────┘   │
               │   RS232   CAN   │      hall/phase sense       │
               └─────┼──────┼────┼─────────────────────────────┘
                     │      │    │
        ┌────────────▼──┐ ┌─▼────┴─────────┐ ┌──────────────────┐
        │ KLS Config    │ │ Broadcast CAN   │ │ Hall A/B/C       │
        │ (PC/Android)  │ │ 2.0B or J1939   │ │ Throttle 0-5V    │
        │ 4-pin RS232   │ │ 250k/1M         │ │ Brake_AN / 12V   │
        │ + USB-RS232   │ └─────────────────┘ │ Temp KTY84/KTY83 │
        │ cable or BT   │                     │ FWD / REV / ECO  │
        └───────────────┘                     └──────────────────┘
```

Configuration is **RS-232 only** (4-pin connector + a Z-TEK USB-RS232 cable, or Kelly's Bluetooth dongle). CAN is a *reporting/control* channel for the vehicle, not a config channel. This matches the ASI design, and is the opposite of VESC.

# 3. Bus Protocols

## 3.1 Broadcast CAN (KLS-D / KLS-8080I / IPS)

Kelly's FAQ states the architecture plainly: *"Kelly Sinusoidal wave controller KLS-D/KLS-8080I/IPS supports Broadcast type CAN bus which is based on SAE J1939 and CAN2.0B protocol."* And for the trapezoidal families: *"CAN2.0A (1 Mbps) or J1939 (250 Kbps)."*

"Broadcast type" means: the controller **emits** a periodic set of frames (status) and **listens** for a small set of command frames. There is no request/response layer, no object dictionary, no node management — it is a fixed, documented frame map. The document is:

`https://media.kellycontroller.com/new/Sinusoidal-Wave-Controller-KLS-D--8080I-8080IPS-Broadcast-CAN-Protocol.pdf`

## 3.2 J1939 framing

Because it is "based on J1939", the 29-bit extended identifier is PGN-structured:

```
 28 26 25 24 23        16 15        8 7          0
┌─────┬─────┬───────────┬───────────┬───────────┐
│PRIO │ R/DP│   PDU-F   │   PDU-S   │ SOURCE    │
│ 3b  │  2b │    8b     │    8b     │  ADDR 8b  │
└─────┴─────┴───────────┴───────────┴───────────┘
   prio(6 default)  PGN = R/DP|PDU-F|PDU-S   src = controller address

 For a PDU1 PGN (PDU-F < 0xF0) the PDU-S byte carries the destination
 address; for PDU2 PGNs it is part of the PGN itself.
```

So a received frame can be decoded to `(priority, PGN, source)`. Kelly assigns a configurable **controller address** (the "source address"), which is the one parameter you must know before you can filter its frames.

## 3.3 Practical sniffing session

```bash
# 500 kbit/s is the usual default on Kelly broadcast; the protocol doc
# specifies the PGN map, the rate, and the address, per family.
sudo ip link set can0 up type can bitrate 500000

# See everything the controller emits
candump -tz can0

# Filter to a plausible Kelly source address (e.g. 0x03)
candump can0,0:0,#FFFFFFFF | grep -i " 03$"

# Decode J1939 PGN structure with can-utils' parser
candump -tzl can0       # -l enables log-format decoding where available
```

```python
# Parse a J1939 extended ID from a SocketCAN frame
def j1939_decode(can_id):
    src  = can_id & 0xFF
    pdu_s = (can_id >> 8) & 0xFF
    pdu_f = (can_id >> 16) & 0xFF
    dp   = (can_id >> 24) & 0x01
    r    = (can_id >> 25) & 0x01
    prio = (can_id >> 26) & 0x07
    pgn  = (dp << 16) | (r << 17) | (pdu_f << 8)
    if pdu_f < 0xF0:
        pgn = (dp << 16) | (r << 17) | (pdu_f << 8)   # PDU1: pdu_s is destination
    else:
        pgn = (dp << 16) | (r << 17) | (pdu_f << 8) | pdu_s
    return dict(prio=prio, pgn=pgn, src=src, dst=None if pdu_f >= 0xF0 else pdu_s)

# e.g. 0x18FF50E5 -> J1939-ish; 0x18 = prio 6, 0xFF = PDU-F, 0x50 = PDU-S, 0xE5 = src
print(j1939_decode(0x18FF50E5))
```

## 3.4 Trapezoidal families (KBS/KEB/KBL/KHB/KDHE/HPM)

These use **CAN 2.0A (11-bit, up to 1 Mbps)** or J1939 at 250 kbps, also broadcast. The 11-bit ID gives you far less room for a PGN map, so the frame set is smaller and fixed per family — read the family-specific broadcast protocol PDF, they are *not* interchangeable.

# 4. Firmware

**Closed source.** There is no community firmware port for Kelly hardware, unlike the STM8-based KT and TSDZ2. The reason is structural: Kelly's MCU is a proprietary 32-bit part with (on later revisions) readout protection, there is no published schematic, and there is no SWIM-like single-pin debug that survives on a potted board.

What *is* fully documented, and what you actually program against:

- **Programmable parameters** (Chapter 4 of the KLS-S manual) — the entire tuning surface, with ranges and factory defaults.
- **Broadcast CAN protocol PDF** — the frame map.
- **Identification Angle** procedure, which must be run once per motor before the controller will drive it.

That last item is the Kelly-specific gotcha: *"people need to do Identification angle function for KLS controller before running the motor. The controller needs to be connected to batteries, motor and throttle before Identification operation"* — i.e. it cannot be done on a bench with only PWR (pin 7) powered. It needs the full power stage energised and the motor connected and free to move.

## 4.1 Parameter groups (KLS-S manual Chapter 4)

| Group | Parameters |
|---|---|
| **Control** | TPS Dead Low/High, Accel Time, Accel Rls Time, Brake Time, Brake Rls Time, BRK_SW Brk %, BRK_AD Brk % |
| **Torque mode PID** | Torque Speed KP (0–10000, default 3000), Torque Speed KI (0–500, default 80), Speed Err Limit (50–4000, default 1000) |
| **Speed** | Max Speed (rpm, 0–15000, default 4000), Max Fwd Speed % (20–100, default 100), Max Rev Speed % (20–100, default 100), Midspeed/Lowspeed Forw/Rev % (20–100, default 100) |
| **Limits** | Motor current %, Battery current %, Low Battery Voltage, Overvoltage, Motor/FET temp |
| **Frequency** | Max output Fre (Hz, default 1000) — *"It will affect the top speed of the motor… Please don't set it 1000Hz above"* |

Note the explicit factory caution in the manual: *"The default parameters of the controller are not recommended for all applications."*

# 5. Hardware Details

- **PCB:** FR4, MOSFETs on a heavy copper island with a heatsink pressed on. Larger KLS models are aluminium-backed.
- **Power stage:** 6 or 12 N-channel MOSFETs; 48–84 V rail; synchronous rectification for high efficiency in the sinusoidal families.
- **Sensing:** three hall inputs with pull-ups (open collector supported), 0–5 V throttle, and **KTY84-130/150 or KTY83-122 thermistor** for motor temperature (the manual names these parts explicitly — use exactly these, the curve is in the parameter set).
- **I/O (DJ7091Y-2.3-11 main connector):** pin 14 REV_SW, 12 FWD (or high-speed switch), 11 +12 V, 22 ECO (low-speed switch), **33 CAN_H**, 7 PWR, **34 CAN_L**, 25 12 V brake switch.
- **DJ7091Y-2.3-21 (control):** 15 Micro_SW (throttle switch), 3 Throttle 0–5 V, 20 RTN, 8 Meter (hall copy signal), 4 +5 V (<40 mA), 2 Brake_AN (brake variable regen **or** boost — same pin).
- **DJ7061Y-2.3-21 (motor/hall):** 21 RTN, 1 Temp, 5 +5 V, 18 Hall A, 17 Hall B, 16 Hall C.
- **Port conflict to remember:** *"Boost and brake analog regen use the same port (pin 2). When boost is enabled… the brake analog regen mode is inactivated automatically. Both cannot be used at the same time."*

# 6. MCU & Chipset

Proprietary 32-bit controller. Kelly does not publish the part number, and the manual is written entirely at the parameter/frame level. Operationally what matters is the consequence, not the silicon:

- No community firmware, no SWIM, no `stm8flash` route.
- Configuration is exclusively through RS-232 with Kelly's tools.
- Readout protection is present on later units; bench extraction of firmware is not a realistic objective.
- Everything you can achieve on a Kelly you achieve through **parameters** and **CAN frames** — which is sufficient for every derestriction and integration goal in this study.

# 7. Debug & Extraction

## 7.1 RS-232 configuration link

```bash
# Wire a USB-RS232 adapter (or Z-TEK cable) to the 4-pin RS232 port.
# Confirm the port and framing:
python3 -c "import serial; s=serial.Serial('/dev/ttyUSB0', 19200, timeout=1); print(s.is_open)"

# Sniff the config traffic without the Kelly GUI (find the real baud first)
stty -F /dev/ttyUSB0 19200 raw -echo
cat /dev/ttyUSB0 | xxd -g1 | head
```

Capture a full "read all parameters" in the Kelly KLS Configuration program with a logic analyser or a `socat` tee — the resulting stream is a complete backup of the controller that no tool version can invalidate:

```bash
# Bidirectional tap between GUI and controller
socat -d -d -x /dev/ttyUSB0,raw,echo=0 PTY,link=/tmp/kelly_pty,raw,echo=0
# point the Kelly GUI at /tmp/kelly_pty; -x dumps hex in both directions
```

## 7.2 CAN capture

```bash
candump -tzl can0 | tee kelly_can.log
# Then filter to a single PGN / source once identified
```

Because the protocol is broadcast, a passive log over one full operating cycle (power-on → idle → throttle → brake → regen → shutdown) captures *every* frame the unit will ever send. That log plus the broadcast protocol PDF is a complete interface specification.

## 7.3 Fault reading

Kelly exposes fault codes in the PC software and the Android app. The fault log distinguishes overcurrent, overvoltage, undervoltage, overtemp, hall error and throttle error — read it *before* changing parameters, so you know whether the limit you hit was firmware or hardware.

# 8. Speed Limiter Derestriction

Three parameters, in this order:

**(a) `Max Speed [rpm]`** — the hard ceiling. Range 0–15000, **default 4000**. *"Software version 0109 can support 15000RPM settings in user program."* Confirm your firmware version first; an older unit will silently clamp.

**(b) `Max Fwd Speed %`** — 20–100 %, default **100 %**. It is a percentage *of* Max Speed, so it can only reduce. Check it is not the one biting you (some OEM-configured units ship at 50 %).

**(c) `Max output Fre [Hz]`** — default **1000 Hz**, and the manual warns *"It will affect the top speed of the motor… Please don't set it 1000Hz above."* This is the electrical ceiling, not the mechanical one. Setting it above 1000 Hz is explicitly outside Kelly's supported envelope.

```python
# Sanity-check the physical ceiling before touching parameters
# For a PMSM: rpm_max ~= 60 * f_electrical / pole_pairs
def rpm_from_hz(f_hz, pole_pairs):
    return 60.0 * f_hz / pole_pairs

def road_speed_kph(rpm, wheel_inch, reduction=1.0):
    circ = wheel_inch * 0.0254 * 3.14159265
    return (rpm / reduction) * circ * 60.0 / 1000.0

# 1000 Hz, 4 pole pairs, 26" wheel, 1:1:
r = rpm_from_hz(1000, 4)
print(r, road_speed_kph(r, 26))    # 15000 rpm -> 1862 kph (electrical limit is not the binding one)
```

That calculation is the point: on a hub motor the *thermal* and *battery-voltage* limits bind long before the frequency limit. Derestricting a Kelly is easy; not melting it is the engineering.

**Regen caveat:** Kelly's own FAQ: *"Controller will check overvoltage limit as doing regen. As battery voltage approaching the limit, it will reduce regen. It will stop regen if reached the limit."* On a full pack, regen therefore disappears — expected, not a fault.

# 9. Throttle & Power Tuning

The Kelly throttle stack is explicit and well-documented:

| Parameter | Range | Default | Effect |
|---|---|---|---|
| TPS Dead Low | 5–40 | **20 %** (=1.0 V) | Throttle effective start |
| TPS Dead High | 60–95 | **80 %** (=4.0 V) | Throttle effective end |
| Accel Time | 1–250 (×0.1 s) | 10 (1.0 s) | TPS torque 0→max |
| Accel Rls Time | 1–250 | 1 | max→0 |
| Brake Time | 1–250 | 15 | brake torque 0→max |
| Brake Rls Time | 1–250 | 1 | max→0 |
| BRK_SW Brk % | 0–50 | 10 | brake-switch regen strength |
| BRK_AD Brk % | — | — | analog regen strength |
| Torque Speed KP/KI | 0–10000 / 0–500 | 3000 / 80 | torque-mode PID |

The manual's own guidance on PID: *"If you think the acceleration performance is very very strong, please adjust them to a lower value respectively."* In practice lower KP if the bike surges, raise KI slightly if it feels laggy under load, and leave Speed Err Limit alone unless you are chasing a hunting oscillation.

Three regen modes exist and **only one may be active**: "Releasing Throttle Starts Regen", "Brake Switch Regen" (default), "0–5 V Signal Regen" (requires a 0–5 V brake sensor). Kelly's FAQ warns release-throttle regen is *"No recommended for road vehicle because you will lose free running."*

# 10. BMS & Charger Handshake Elimination

**Nothing to eliminate at the protocol level.** Kelly controllers manage the battery purely by voltage and current:

- *"Monitoring battery voltage. The controller will stop driving if the battery voltage is too high. When the battery voltage is low, it will progressively cut back motor drive power as the battery voltage drops. It will also stop driving if the battery voltage reaches the preset Low Battery Voltage value."*
- *"Built-in current loop and over current protection."*
- *"The controller keeps monitoring battery recharging voltage during regen braking."*

No BMS data line, no handshake, no pack identity. Charging is out-of-band through the pack's own BMS.

The only system-level interlock is the **PWR pin (pin 7)** — the controller's own supply, typically switched by the key/ignition. There is no display authentication, unlike KT.

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | per model: 48 V (KLS48xx), 72 V (KLS72xx), 84 V (KLS84xx) |
| Current | rated A in the model name (e.g. KLS4812 = 12 A) |
| Chemistry | set `Low Battery Voltage` and overvoltage per cell |
| Connector | B+/B−, 2 wires |
| Data | none |

Set `Low Battery Voltage` from your cell floor, not from the old pack's label. And note the manual's overvoltage warning — Kelly stops driving on overvoltage, which matters on a fresh-charge 84 V pack on a 72 V-controller (a fully charged "72 V" Li-ion pack is 84 V, right at the limit).

# 12. Third-Party Charger Support

Not in the charge path — generic CC/CV to the pack, any chemistry, any current within the pack's rating. The controller-specific consideration is regen headroom (§8), not charging.

# 13. Full Install & Use Manual

## 13.1 Bench + Identification Angle

```
1. Wire B+ (with precharge), B−, motor three phases, halls A/B/C, throttle, and PWR (pin 7).
2. Connect RS-232 → PC or the Bluetooth dongle → Android.
3. Launch KLS Configuration. Connect.
4. Run "Identification Angle". THE MOTOR MUST BE CONNECTED, POWERED AND FREE TO ROTATE.
   The manual is explicit: powering only PWR with no motor/throttle is not enough.
5. The controller measures and stores the motor's electrical angle.
```

## 13.2 Configure

```
Control  : TPS Dead Low/High from an actual multimeter sweep of your throttle
Speed    : Max Speed [rpm], Max Fwd/Rev %
Limits   : Battery current %, Motor current %, Low Battery Voltage, Overvoltage
Temp     : FET and motor curve (KTY84-130/150 or KTY83-122)
CAN      : baud (250k/500k/1M per family), controller source address
```

## 13.3 Verify

```bash
candump -tz can0 | head -40     # confirm frames arrive at expected rate
```
Then ride at 50 % current, read the fault log, and only then raise limits.

## 13.4 Backup

Save the exported parameter file *and* a `socat -x` capture of a full read-all. Two independent backups, because Kelly tool versions are not forward-compatible with old parameter files in every case.

# 14. Tools & Software

| Tool | Role |
|---|---|
| **Kelly KLS Configuration program** | Official PC config (Windows) |
| **Kelly Android app** | Config/telemetry from a tablet (preferred by Kelly for Identification) |
| **Z-TEK USB-RS232 cable** or **Kelly Bluetooth dongle** | Physical link |
| **Broadcast CAN Protocol PDF** | Frame map for KLS-D / 8080I / 8080IPS |
| **can-utils** (`candump`, `cansend`, `canbusload`) | Sniff and replay |
| **`socat`** | Transparent RS-232 tap for capturing the config protocol |
| **`python-can`** | Scripted CAN work with J1939 helpers |
| **`media.kellycontroller.com`** | Official manual/protocol PDF host |

# 15. ASCII Diagrams

## 15.1 Boot / Identification flow

```
 Power on (PWR pin 7)
        │
        ▼
 ┌──────────────────────┐
 │ Identification Angle │── NOT DONE ──► motor will not run
 │ (needs motor + thr)  │
 └──────────┬───────────┘
            │ DONE
            ▼
 ┌──────────────────────┐
 │ Normal operation     │──► broadcast CAN frames to the vehicle
 │ FOC / SVPWM          │──► accepts throttle, brake, FWD/REV/ECO
 └──────────────────────┘
```

## 15.2 Shared pin hazard

```
   pin 2 (Brake_AN)
        │
        ├──── Brake variable regen (if Boost DISABLED)
        │
        └──── Boost / full-power button (if Boost ENABLED, regen auto-off)
                                     ▲
                       you cannot have both — pick one, in software
```

## 15.3 Speed authority chain

```
 Throttle (0-5V, 1.0-4.0V effective)
      │
      ▼
 Torque/current PI  ──► FOC ──► motor
      ▲                 ▲
      │                 │
 Limits: Motor %,   Electrical ceiling:
 Battery %,         Max output Fre [Hz]  (default 1000)
 Low Batt V,
 Overvoltage,
 FET/motor temp
      │
      └── Max Speed [rpm] × Max Fwd Speed %   ◄── the derestriction target
```

# 16. References

1. `https://media.kellycontroller.com/new/Kelly-Cheetah-series-KLS-SUserManualV2.12.pdf` — KLS-S user manual Rev 2.1.2, Feb 2025 (model table, parameters, pinouts).
2. `https://media.kellycontroller.com/new/Kelly-Cheetah-series-KLS-SUserManual-2.pdf` — V1.26 (parameter ranges, defaults, Identification Angle).
3. `https://media.kellycontroller.com/new/Kelly-Cheetah-series-KLS-SUserManualV1.29.pdf` — V1.29 (DJ7091Y pin definitions incl. CAN_H 33 / CAN_L 34).
4. `https://www.cloudelectric.com/v/vspfiles/files/technical-documents/kelly/KLS/Kelly%20KLS-S%20User%20Manual.pdf` — V1.12 (parameter table with factory defaults).
5. `https://media.kellycontroller.com/new/Sinusoidal-Wave-Controller-KLS-D-8080I-8080IPS-Broadcast-CAN-Protocol.pdf` — broadcast CAN protocol.
6. `https://kellycontroller.com/faqs` — CAN availability per family, J1939/2.0A, regen behaviour.
7. `https://kellycontroller.com/support.php` — tool and Identification Angle downloads.
8. `https://manpages.debian.org/bullseye/can-utils/candump.1.en.html` — can-utils.
9. `https://python-can.readthedocs.io/` — python-can, incl. `can.interfaces.socketcan` and J1939 support.
