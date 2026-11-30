---
title: Ananda (M60, M100, M129, M600) — Mid-Drive Controllers, CAN Frame IDs & Reverse-Engineering Status
vendor: Ananda Drive Techniques (Suzhou)
mcu: STM32F103-class (per community RE; not vendor-confirmed)
bus: CAN (display link, Bafang-compatible CAN IDs); UART on some variants
status: active-research — NO open-source firmware exists
tags: [ebike, firmware, ananda, stm32, can, mid-drive]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** Ananda is a big Chinese motor maker (think
> "Bafang's quieter sibling") — their motors are inside lots of Decathlon and
> budget-brand e-bikes. **The honest news: there is no public way to unlock or
> re-flash them yet.** No free software exists, no published protocol. You can
> still derestrict most of them by *spoofing* the speed signal, but you can't
> load custom firmware. This note documents what *is* known (the CAN frame IDs
> people have guessed from reverse-engineering the display) and what isn't.

**Ananda Drive Techniques** (Suzhou) is one of the largest Chinese mid-drive OEMs after Bafang. Their drives appear on Decathlon, Canyon-adjacent budget brands, and a large share of white-label e-bikes; they also sell direct through `ananda-drive.com` (catalogue: `.../catalog-2026-ebike-compressed.pdf`).

| Motor | Class | Nominal | Notable |
|---|---|---|---|
| **M60** | mid-drive, compact | 36 V / 250 W | The one most reverse-engineered on forums |
| **M80** | mid-drive | 36–48 V, 250–500 W | |
| **M100** | mid-drive | 36–48 V, 350–500 W | |
| **M129** | mid-drive | 36/48 V, 250–350 W | Common Decathlon/OEM fitment |
| **M600** | mid-drive, higher | 48 V, 500–750 W | Torque sensor, more power |
| **M800 / M1000** | mid-drive | 48 V, 750–1000 W | Larger |
| Rear/front hubs | hub | 250–500 W | |
| **Ananda "Link" display family** | — | — | The display line that pairs with the drives |

**Status relative to the TSDZ2: this is the difficult case.** There is **no open-source Ananda firmware**, no published protocol, no SWIM/JTAG documentation, and no community port. What exists is community reverse engineering — CAN frame IDs recovered from display-translator projects, forum threads, and a handful of people who have put a Bafang CAN display on an Ananda drive.

The reason this matters for the vault: the Ananda work in this study is **observational and protocol-level**, not firmware-level. Where the TSDZ2 note hands you an `stm8flash` command, this note hands you a frame ID and a test procedure.

# 2. Module Comms Topology

```
                ┌─────────────────────────────────────────────┐
                │           ANANDA MID-DRIVE UNIT             │
                │                                             │
   B+ ─────────►│  ┌────────────────┐  6×PWM  ┌───────────┐  │
   B− ─────────►│  │  STM32F103-    │────────►│ 3-phase   │──┼─► motor
                │  │  class MCU     │         │  bridge   │  │
                │  └──┬────────┬────┘         └─────┬─────┘  │
                │   CAN/UART    │  integrated torque  │       │
                │   (display)   │  sensor + speed     │       │
                └───────┼───────┴─────────────────────┴───────┘
                        │
        ┌───────────────▼────────────────┐
        │ Display (Ananda "Link" or a    │
        │ Bafang CAN display via adapter)│
        └────────────────────────────────┘
                        │
                   ┌────▼──────────────┐
                   │ Battery (often     │
                   │ in-frame, 2-wire + │
                   │ sometimes a data   │
                   │ line to the display│
                   │ for SOC)           │
                   └────────────────────┘
```

The critical architectural difference from TSDZ2/KT: **the display is a CAN peer that expects a specific vendor's frame set.** Ananda drives are widely reported to work with **Bafang CAN-protocol displays** (850C, 860C, DPC-family) — which is why the reverse-engineering community could get anywhere at all: the Bafang CAN map was already partly documented, and the Ananda map is close enough that a translator can be written.

# 3. Bus Protocols

## 3.1 CAN frame IDs (recovered)

The clearest public evidence is in **stancecoke's `BionX_Minimal_Translator`** repo, `Inc/CAN-Registers.h`, which carries Ananda/Bafang-family register IDs. The constants (decimal, in the header) convert to:

| Decimal constant | Hex | Direction (from name) |
|---|---|---|
| 419299823 | `0x18FF00EF` | `CON_ALIVE` (controller heartbeat) |
| 419300079 | `0x18FF01EF` | `CON_SPEED2` |
| 419300335 | `0x18FF02EF` | `CON_SPEED1` |
| 419300591 | `0x18FF03EF` | `CON_ODO` (odometer) |
| 419300847 | `0x18FF04EF` | `CON_UNKOWN_1` (unidentified) |
| 419301103 | `0x18FF05EF` | `DIS_STARTUP` |
| 419301359 | `0x18FF06EF` | `CON_WHEEL_CIRCUMFERENCE` |
| 419234088 | `0x18FF00E8` | `DIS_ALIVE` (display heartbeat) |
| 419234344 | `0x18FF01E8` | `DIS_ASSIST` (assist level) |
| 403895535 | `0x18140FEF` | `CON_STARTUP` |

**Reading the structure:** every ID is `0x18FF0xEF` / `0x18FF0xE8`. That decomposes as a **J1939-style 29-bit frame**:

```
 0x18 FF 0xNN 0xEF
  │   │   │     │
  │   │   │     └── source address: 0xEF = controller, 0xE8 = display
  │   │   └──────── PGN low byte (function code): 0x00 alive, 0x01 speed,
  │   │             0x02 speed, 0x03 odo, 0x04 unknown, 0x05 startup,
  │   │             0x06 wheel circumference
  │   └──────────── PGN PDU-S (0xFF ⇒ PDU2, so PGN = 0xFF00 + low byte)
  └──────────────── priority 6 (0x18 >> 3)
```

So the Ananda display link is **J1939-framed, 250 kbit/s**, with the controller at source `0xEF` and the display at `0xE8`. That single observation is the whole basis for a working translator, and here is it as code:

```python
# Reconstruct the Ananda/Bafang-family CAN ID map from the constants
IDS = {
    "CON_ALIVE":               419299823,  # 0x18FF00EF
    "DIS_ALIVE":               419234088,  # 0x18FF00E8
    "DIS_ASSIST":              419234344,  # 0x18FF01E8
    "CON_SPEED2":              419300079,  # 0x18FF01EF
    "CON_SPEED1":              419300335,  # 0x18FF02EF
    "CON_ODO":                 419300591,  # 0x18FF03EF
    "CON_UNKOWN_1":            419300847,  # 0x18FF04EF
    "DIS_STARTUP":             419301103,  # 0x18FF05EF
    "CON_WHEEL_CIRCUMFERENCE": 419301359,  # 0x18FF06EF
    "CON_STARTUP":             403895535,  # 0x18140FEF
}

def j1939(can_id):
    src   = can_id & 0xFF
    pdu_s = (can_id >> 8) & 0xFF
    pdu_f = (can_id >> 16) & 0xFF
    prio  = (can_id >> 26) & 0x07
    pgn   = (pdu_f << 8) | (pdu_s if pdu_f >= 0xF0 else 0)
    return dict(prio=prio, pgn=hex(pgn), src=hex(src))

for name, eid in IDS.items():
    eid29 = eid & 0x1FFFFFFF          # strip the Python-int sign/flag bits
    print(f"{name:<26} {eid29:#010x}  {j1939(eid29)}")
```

```bash
# Practical session against a live Ananda drive
sudo ip link set can0 up type can bitrate 250000     # J1939 rate
candump -tz can0 | tee ananda_can.log
# Confirm heartbeats at 0xEF and 0xE8, then map payload bytes by
# changing ONE thing at a time (assist level, then wheel size) and diffing.
```

## 3.2 The one change you actually need

`DIS_ASSIST` (`0x18FF01E8`) is the display→controller assist-level frame. `CON_WHEEL_CIRCUMFERENCE` (`0x18FF06EF`) and `CON_SPEED1/2` are the speed path. Those three are the entire derestriction surface: if the controller accepts a wheel circumference from the display and the display accepts an assist frame, then **a microcontroller on the bus can present itself as the display** and set whatever speed/assist policy it likes — exactly the KT strategy in `KT_Generic.md`, but over CAN.

```python
import struct, can
bus = can.interface.Bus(channel='can0', interface='socketcan')

def dis_assist(level, bus_id=0x18FF01E8):
    """Present as the display and ask for an assist level."""
    payload = bytes([level, 0, 0, 0, 0, 0, 0, 0])
    bus.send(can.Message(arbitration_id=bus_id, data=payload,
                         is_extended_id=True))

# NOTE: only do this on hardware you own, with the wheel off the ground first.
```

# 4. Firmware

**No open-source firmware exists.** Searches for an Ananda firmware port across GitHub, Endless Sphere and Pedelecforum return forum threads and a display-translator project (BionX↔Bafang), not a controller firmware.

What is established:
- The controller side is **closed**, MCU class inferred (STM32F103) but not vendor-confirmed.
- Ananda drives are **compatible with some Bafang CAN displays**, per multiple Endless Sphere reports (thread `ananda-m60-motor-canbus-programming.129156`) and the Pedelecforum deep-dive (`deep-dive-ananda-controller-mit-bafang-can-display.82950`). This compatibility is the entry point: a Bafang display that boots on the drive proves the frame set overlaps, and lets you read out the assist/speed fields by observation.
- Display-side translation projects exist (`stancecoke/BionX_Minimal_Translator`), which is why the register header above is public at all.

**Practical consequence:** you cannot flash an Ananda drive in this study. You can:
1. Replace or interpose the display on CAN.
2. Rewrite the wheel circumference and assist frames the controller accepts.
3. Log and reverse the controller's status frames for diagnostics.

That is a genuine but bounded capability, and it should be written down as bounded rather than dressed up as a firmware path.

# 5. Hardware Details

- **PCB:** controller integrated inside the mid-drive gearbox; not a serviceable module. Access requires splitting the drive housing, which is glued/gasketed on most units.
- **Power stage:** 6 × MOSFETs on the motor-side board, thermally coupled to the housing.
- **Sensing:** integrated **torque sensor** in the crank assembly (Ananda's selling point versus Bafang's sometimes-optional torque sensing), cadence, motor hall sensors, speed (wheel magnet or motor-derived), and temperature.
- **Comms:** CAN (or UART on some earlier variants) out to the display via a 5-pin or 4-pin waterproof connector; battery connector separate.
- **Service access:** the display connector is externally accessible; everything else is not.

# 6. MCU & Chipset

**STM32F103-class, per community reverse-engineering inference** — not confirmed by Ananda. The inference comes from firmware reads on related boards and from the capability envelope (CAN peripheral, FOC at mid-drive PWM rates, integrated torque-sensor ADC). Treat it as a working hypothesis: the *implication* (ARM Cortex-M3, SWD, possible readout protection) is more reliable than the part number.

Because the controller lives inside the gearbox and is not designed to be opened, the realistic extraction route is **not** SWD — it is the CAN bus, which is externally exposed.

# 7. Debug & Extraction

Ordered by practicality on a unit you own:

## 7.1 Passive CAN capture (zero risk, start here)

```bash
sudo ip link set can0 up type can bitrate 250000
candump -tz can0 | tee ananda_baseline.log
# One full operating cycle: power-on, assist 0..5, walk mode if present,
# brake, power-off. Everything the drive says is now on disk.
```

## 7.2 Active mapping (change one thing, diff)

```bash
# Baseline vs. "assist level 3 selected" vs. "wheel size changed in display menu"
diff <(sort ananda_baseline.log) <(sort ananda_assist3.log) | head -40
```

Any frame that changes is either the assist frame (display→controller) or a status frame echoing it. That is the map.

## 7.3 Display interposition

Fit a known-good Bafang CAN display. If the drive boots and responds, you can now vary assist and wheel size from a documented UI and observe the resulting frames — far easier than fabricating frames blind. This is the single highest-value step and it requires no firmware work.

## 7.4 Physical

Opening the drive voids any warranty and risks the gasket. If you do it on a unit you own: photograph the control board, read the MCU marking, then check for an SWD header before doing anything further. Expect readout protection on a production drive.

# 8. Speed Limiter Derestriction

Ananda drives are **regionally speed-capped by firmware and by the display**. There are two surfaces:

**(a) Display menu** — on Ananda's own "Link" displays, wheel size and a speed limit are menu items, sometimes behind an OEM code. On Bafang displays fitted as replacements, the 850C/860C/DPC menus expose wheel circumference and a speed limit; setting these on an Ananda drive does change reported speed (and thus the effective cut) on units where the controller derives speed from the display's circumference (`CON_WHEEL_CIRCUMFERENCE`).

**(b) CAN interposition** — present as the display and supply a favourable wheel circumference / accept a higher speed frame. This is where the frame IDs above are the tool. Because `CON_WHEEL_CIRCUMFERENCE` is a controller-bound frame, an over-large circumference makes the controller compute a *lower* speed than actual, moving the cut point out. That is the entire trick, and it is a firmware-independent one.

**Honest limits:**
- No confirmed evidence that Ananda controllers accept an arbitrary speed limit over CAN in the way a KT accepts a display frame — this remains a **testable hypothesis**, not a documented capability.
- The EU/regional cap on some OEM drives is enforced from the controller's own firmware with no display authority at all. Test before assuming.

**Test protocol** (do this before writing anything up as fact): baseline log → interpose a known-good display → change wheel circumference by a large factor → ride or spin the motor on a stand → measure actual vs reported speed. If they diverge, the display has authority. If they track, it does not.

# 9. Throttle & Power Tuning

Bounded by the closed firmware. What is available:

- **Assist levels** are the primary tuning surface, and they are what the display sends (`DIS_ASSIST`).
- **Wheel circumference** affects both reported speed and any speed-derived assist behaviour.
- **Torque sensor sensitivity** is set at the display on some Ananda displays, and is not exposed on others.
- **Throttle** is present on throttle-equipped variants (many mid-drives are torque-only). Throttle calibration is not user-accessible on most units.

There is no equivalent to the TSDZ2 OSF torque curve, no current limit field, and no FOC gain tuning. Writing otherwise would be inventing a capability.

# 10. BMS & Charger Handshake Elimination

- **The controller does not require a BMS handshake.** Ananda drives run on pack voltage; the protection is voltage and current based inside the controller.
- **The display may show SOC** from either a battery data line or from voltage. On in-frame OEM packs the display often reads SOC over a data line from the pack; if you swap the pack for a generic one, the display shows a voltage-derived SOC (or nothing) — **a cosmetic loss, not a functional one**.
- **Enabling a third-party pack:** connect B+/B− to the drive's battery input, leave any OEM data line disconnected. If the bike refuses to power up, that is a *system* interlock (keyswitch, display enable, or a pack-detect line) — diagnose it with the CAN capture in §7.1, since the display enable is on the same bus.
- **Charging is out-of-band** through the pack's BMS. The drive has no charge path.

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | 36 V or 48 V per model (M600 = 48 V) |
| Current | per model (250–750 W class) |
| Chemistry | any; the drive's cutoff is a voltage threshold |
| Connector | typically a proprietary in-frame connector on OEM bikes — **this, not the protocol, is the real obstacle** |
| Data | SOC line optional; loss is cosmetic |

The genuine friction point on Ananda is **mechanical and connector-level**: OEM in-frame packs with proprietary mounts and connectors. Replacing one with a generic pack usually means fabricating a mount adapter and rewiring the connector. The electrical/protocol side is easy — there is no handshake to defeat.

# 12. Third-Party Charger Support

Not in the path. CC/CV charger to the pack. On OEM in-frame systems the charge port is part of the pack or the frame, so "third-party charger" means "charger with the right plug for the pack you fitted," not anything the drive participates in.

# 13. Full Install & Use Manual

## 13.1 Characterise the unit

```
1. Photograph the drive label and the display connector (pin count, keying).
2. Identify the display family (Ananda Link vs. a Bafang display already fitted).
3. Set up a CAN interface at 250 kbit/s.
4. Capture one full operating cycle. This log is your baseline.
```

## 13.2 Test display authority

```
1. Capture baseline.
2. Change wheel circumference in the display menu by a large factor (+50%).
3. Re-capture.
4. Diff. Frame changes in the 0x18FF0xE8 group confirm display→controller
   wheel data. Changes in the 0x18FF0xEF group confirm controller echo.
```

## 13.3 Interpose (on hardware you own)

```bash
# Two-node CAN with your MCU acting as the display, drive as the controller
sudo ip link set can0 up type can bitrate 250000
# Send DIS_ASSIST / wheel-circumference frames; log the controller's replies.
```

## 13.4 Third-party battery

```
1. Match voltage (36 V or 48 V per the drive).
2. Provide adequate continuous current for the model's rating.
3. Wire B+/B− to the drive; leave any OEM SOC data line disconnected.
4. If it won't power up: capture CAN, look for the enable/startup frames
   (DIS_STARTUP 0x18FF05EF, CON_STARTUP 0x18140FEF) and determine
   whether the display must be present.
```

## 13.5 Backups

There is no firmware backup to take. Your artefacts are: the CAN baseline log, the display model/version, and photographs of the connectors. Keep them — they are the only reproducible record of this unit.

# 14. Tools & Software

| Tool | Role |
|---|---|
| **can-utils** (`candump`, `cansend`, `canbusload`) | Capture and replay |
| **SocketCAN** (`ip link set can0 type can bitrate 250000`) | Linux CAN stack |
| **USB-CAN adapter** (candleLight, PEAK, Kvaser) | Physical interface |
| **`python-can`** | Scripted interposition |
| **`stancecoke/BionX_Minimal_Translator`** | Source of the Ananda/Bafang register IDs (`Inc/CAN-Registers.h`) |
| **Bafang CAN display (850C/860C/DPC)** | Known-good display for mapping the drive's expectations |
| **`ananda-drive.com` catalogue** | Model specs |
| **Endless Sphere M60 CANbus thread; Pedelecforum Ananda deep-dive** | Community evidence |

# 15. ASCII Diagrams

## 15.1 J1939 ID decomposition

```
  0x18 FF 0x01 0xE8
  ─┬─ ─┬─ ──┬── ──┬─
   │   │   │     └───── source: E8 = display, EF = controller
   │   │   └─────────── PGN function: 00 alive, 01 assist/speed,
   │   │                02 speed, 03 odo, 05 startup, 06 wheel
   │   └─────────────── PDU-S 0xFF ⇒ PDU2 (PGN includes this byte)
   └─────────────────── priority 6
```

## 15.2 The derestriction hypothesis

```
  Display (real or spoofed)
        │  CON_WHEEL_CIRCUMFERENCE 0x18FF06EF
        │  DIS_ASSIST              0x18FF01E8
        ▼
  Controller computes road speed = f(circumference, speed signal)
        │
        ▼
  If circumference is LARGER than reality → computed speed is LOWER
  than actual → the cut point moves out.
        │
        └─► TEST IT. No published confirmation exists.
```

## 15.3 The honest capability boundary

```
  What you CAN do                    What you CANNOT do
  ─────────────────────────          ─────────────────────────
  Capture CAN (passive)              Flash the controller
  Interpose the display              Read the firmware
  Change assist/wheel frames          Tune FOC / current limits
  Fit a Bafang display               Remove a controller-side cap
```

# 16. References

1. `https://raw.githubusercontent.com/stancecoke/BionX_Minimal_Translator/64a1fc9fb8d92e8945395d8ae90a45318d508550/Inc/CAN-Registers.h` — the source of every frame ID in §3.1.
2. `https://endless-sphere.com/sphere/threads/ananda-m60-motor-canbus-programming.129156/` — M60 CAN programming thread.
3. `https://www.pedelecforum.de/forum/index.php?threads/deep-dive-ananda-controller-mit-bafang-can-display.82950/` — Ananda controller with a Bafang CAN display.
4. `https://ananda-drive.com/wp-content/uploads/2024/03/catalog-2026-ebike-compressed.pdf` — official model catalogue.
5. `https://ananda-drive.com/` — vendor site.
6. `https://kaspars.net/blog/bafang-canbus` — Bafang CAN bus reverse engineering (the sibling frame map).
7. `https://github.com/stancecoke/BionX_Minimal_Translator` — display-translator repo.
8. CiA / J1939-21 — the framing standard the ID structure follows.
9. `https://python-can.readthedocs.io/` — scripted interposition.
