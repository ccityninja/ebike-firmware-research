---
title: ASI / Accelerated Systems (BAC500, BAC800, BAC2000) — CANopen, BACDoor & Parameter Extraction
vendor: Accelerated Systems Inc. (ASI)
mcu: Renesas / STM32 family (BAC series; varies by board)
bus: CANopen (CiA 301/402-style), RS-232 config, analog throttle/brake
status: active-research
tags: [ebike, firmware, asi, bacdoor, canopen, foc]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** Accelerated Systems Inc. (ASI) makes the BAC family of high-end e-bike and light-EV motor controllers (BAC281 up to BAC2000 and the current "BAC6" generation). They're professional-grade, factory-built units with proper CANopen networking (a standard industrial protocol where you read and write settings as numbered "objects" over the CAN wire) and a real Windows config tool called **BACDoor**. Like Kelly, **the setup tool talks over a serial RS-232/USB cable, not over CAN** — so you can reconfigure the controller with one USB cable and never touch the vehicle's CAN network. The good news is everything is documented: BACDoor has a "Read All" and "Export Parameters" that gives you a clean, human-readable copy of the whole configuration, and if you're locked out of the tool you can still enumerate and read the settings over CAN using free tools (`candump`/`cansend` with standard CANopen messages). Speed and power limits are just parameters, but some units ship **OEM-locked**, where fields are hidden in BACDoor and you'd have to try writing the speed object over CAN and then read it back to confirm it stuck. There's no mandatory battery handshake on retail units — the controller runs on its own voltage/current settings — though some OEM builds may need a periodic CAN "heartbeat" frame that you'd have to capture and replay. The firmware itself is closed and usually readout-protected. **Still unsolved:** the proprietary parameter "dictionary" isn't published, so you rebuild it by enumeration or capture BACDoor's traffic with a logic analyser; firmware readout is not normally possible.

**Accelerated Systems Inc.** (Waterloo, Ontario) makes the **BAC** ("Battery-AC", despite the name: BLDC/PMSM) family — professional-grade sinusoidal FOC controllers designed for OEM e-bike and light-EV builders. Unlike the Chinese aftermarket boards, ASI ships a real parameter stack, a real CANopen stack, and a real configuration tool (**BACDoor**).

| Model | Class | Typical use |
|---|---|---|
| **BAC281** | small | e-bike / light assist |
| **BAC355** | low-voltage | e-bike, scooter |
| **BAC500** | mid | e-bike performance, cargo |
| **BAC800** | high | eMTB, light motorcycle |
| **BAC2000** | high | motorcycle-class |
| **BAC4000 / BAC8000** | very high | large EV, custom |
| **BAC6 / BAC6xxx family** | current-gen platform | current documentation is written against "BAC6" |

ASI sells to OEMs and also direct; the same hardware appears rebadged (notably inside the Grin **Phaserunner** and **Baserunner** — see the Phaserunner note). The `support.acceleratedsystems.com` portal is documentation-locked but publicly reachable, and it contains the full BACDoor manual set and the **CAN Setup, Configuration and Communication** document.

**Why it matters for this study:** ASI is where the "professional" features live — genuine CANopen with PDO/SDO, torque-sensor integration, regen, and a parameter model that is *designed* to be read and written by a third party. It is the easiest of the locked-down vendors to integrate with, and the hardest to fully reverse without the OEM parameter dictionary.

# 2. Module Communications Topology

```
                 ┌──────────────────────────────────────────────┐
                 │          ASI BAC CONTROLLER                  │
                 │                                              │
   B+ ──────────►│  ┌──────────────┐  6×PWM    ┌───────────┐   │
   B− ──────────►│  │  MCU (BAC6)  │──────────►│ 3-phase   │───┼──► PMSM
                 │  │  FOC @ 16-25k│           │  bridge   │   │
                 │  └──┬────┬───┬──┘           └─────┬─────┘   │
                 │    CAN  RS232 │      phase shunt   │         │
                 └─────┼────┼────┼────────────────────┼─────────┘
                       │    │    │                    │
        ┌──────────────▼┐ ┌─▼────┴─────┐  ┌───────────▼─────────┐
        │ CANopen bus   │ │ PC (BACDoor)│  │ Hall / encoder      │
        │ (120Ω terminated)│ │ USB-RS232  │  │ Throttle 0-5V       │
        │               │ │ cable       │  │ Brake analog/switch │
        │  • Display    │ └─────────────┘  │ Temp NTC            │
        │  • BMS        │                  │ Torque sensor (opt) │
        │  • Other BAC  │                  └─────────────────────┘
        └───────────────┘
```

**Key: BACDoor talks over a serial link (RS-232/USB-serial), not over CAN.** CAN is for the vehicle network (display, BMS, second controller). This is the opposite of the VESC model, where the config tool and the vehicle bus are the same protocol. Practical consequence: you can leave the CAN bus entirely alone and reconfigure the controller with just a USB-serial cable.

# 3. Bus Protocols

## 3.1 CANopen

ASI's `ASI CAN Setup, Configuration and Communication_v2.pdf` (documented in ASI's support portal at `support.acceleratedsystems.com/`) documents an implementation of **CANopen** as used in the BAC family: standard CiA-301 network management (NMT, SYNC, EMCY, heartbeat) plus a manufacturer-specific **object dictionary** through which every controller parameter is exposed as an SDO entry and, for the hot ones, a PDO mapping.

```
 CANopen frame (11-bit standard ID)
┌──────────────┬───────────┬───────────────────────────┐
│ COB-ID (11b) │ DLC (0-8) │  data                     │
└──────────────┴───────────┴───────────────────────────┘

 COB-ID = function_code(4 bits) << 7 | node_id(7 bits)

 0x000  NMT          (start/stop/reset node)
 0x080  SYNC / EMCY  (0x80+node_id = EMCY)
 0x180  TPDO1        (transmit PDO, controller → bus)
 0x200  RPDO1        (receive PDO, bus → controller)
 0x280  TPDO2
 0x300  RPDO2
 0x580  TxSDO        (answers to SDO reads)
 0x600  RxSDO        (SDO requests)
 0x700  heartbeat    (0x700 + node_id)
```

A BAC at node 1 therefore answers SDO reads on `0x581`, receives on `0x601`, and heartbeats on `0x701`. Its parameters are then read by standard expedited SDO:

```
 SDO upload request (read an object):
   ID 0x601  data: 40 <idx_lo> <idx_hi> <sub> 00 00 00 00
   (0x40 = "initiate upload, expedited")
 SDO upload response:
   ID 0x581  data: 4B <idx_lo> <idx_hi> <sub> <d0> <d1> 00 00
   (0x4B = expedited, 2 bytes of payload)
```

That is generic CANopen, so `canopen` libraries and `candump` work *unmodified* once you have the object dictionary — which is the only missing piece.

## 3.2 Reading the parameter set with standard tools

```bash
# SocketCAN bring-up on a 500k bus (typical for vehicle networks)
sudo ip link set can0 up type can bitrate 500000

# Watch everything, including the controller's heartbeats and PDOs
candump -tz can0

# Standard SDO read: object 0x2000 sub 0 at node 1 (example object)
cansend can0 601#4020000000000000
candump can0 -n 1     # the 0x581 reply appears here

# Dump the object dictionary by brute-forcing SDO reads
for idx in $(seq 0x2000 0x2100); do
  printf -v fr "601#40%02x%02x0000000000" $((idx & 0xff)) $((idx >> 8))
  cansend can0 "$fr"
done
```

Anything that answers a `0x40` upload is a live object; the payload tells you its size. From there you can build a dictionary of *this specific firmware*, which is precisely what BACDoor's "export parameters" file gives you in the legitimate path.

## 3.3 Serial (BACDoor)

BACDoor connects over RS-232 (often via a USB-serial adapter, 3-pin or DB9 depending on harness) and speaks ASI's own binary parameter protocol. The BACDoor UI exposes the same object dictionary: every parameter is a named entry with a min/max/units, organised into tabs (Motor, Throttle, Brake, Limits, Communications, Protections). **Export/Import** writes a text/CSV parameter file — this is the artefact to capture, since it is effectively a readable copy of the controller's configuration.

# 4. Firmware

**Not open source.** ASI's firmware is a closed binary. This is the honest differentiator versus VESC: the BAC family is a well-documented *parameter surface* over a proprietary control loop.

What is publicly documented:
- **BACDoor** (the configuration tool) — parameter set, wiring, commissioning workflow.
- **ASI CAN Setup, Configuration and Communication v2** — the CANopen mapping and the object dictionary conventions.
- Firmware update files distributed through ASI/support portal per hardware revision.
- The `BAC6/software_configuration/` tree — communication, BACDoor, and configuration sections.

Extraction routes, in order of practicality:

1. **BACDoor export** — legitimate, complete, and it *is* the parameter dump.
2. **CANopen SDO enumeration** — as in §3.2, rebuilds the dictionary of live objects without the tool.
3. **Serial sniffing** — a logic analyser on TX/RX during a BACDoor "read all" captures the entire parameter transfer in plaintext.
4. **Firmware readout** — depends on the MCU's protection. BAC boards typically have readout protection enabled on production units; some earlier revisions do not.

# 5. Hardware Details

- **PCB:** 4-layer, MOSFETs on heavy copper with thermal vias; BAC800/BAC2000 use aluminium-backed construction.
- **Power stage:** 6 × N-channel MOSFETs, high-current gate drivers, **phase-current shunts per phase** (true three-shunt FOC — the reason ASI's motor detection is accurate).
- **Sensing:** phase currents ×3, bus voltage, FET and motor NTC, hall inputs, encoder input (quadrature or SPI), 0–5 V analog throttle and brake, switch inputs, and on many variants a **torque sensor** analog input.
- **Comms:** CAN transceiver (120 Ω terminable), RS-232 transceiver, and discrete I/O.
- **Protections:** per-phase overcurrent, over/under voltage, FET and motor thermal derating, stall detection, and a full fault log readable in BACDoor.

# 6. MCU & Chipset

ASI does not publish a per-model MCU table; the BAC family spans Renesas and STM32-class parts across revisions, and the BAC6 generation is the current platform. What is documented and operationally relevant is the **feature set the MCU must support**, which is the FOC pipeline: at least three simultaneous current-sense ADC channels, a complementary PWM timer with dead-time insertion, a CAN peripheral, and enough flash for the parameter dictionary. Practically, the same class of silicon as the VESC's STM32F405 with more analog front-end.

To identify silicon on a unit you have in hand: photograph the MCU marking under magnification, then read the datasheet for the debug interface — a 10-pin Cortex SWD header (or 4 pads) is the tell for an ARM part. If the header is populated, readout protection status is testable with OpenOCD before you plan anything further.

# 7. Debug & Extraction

## 7.1 BACDoor workflow (the supported path)

```
1. Wire USB-RS232 to the controller's serial pins (TX/RX/GND), controller powered.
2. Launch BACDoor → select the matching .bcd/.xml device profile for the hardware revision.
3. Connection → Read All. The full parameter tree populates.
4. File → Export Parameters  →  saves the complete configuration.
5. File → Import Parameters  →  restores it on another unit.
```

Capturing the *serial stream* during step 3 with `sigrok-cli` or a logic analyser gives you the raw parameter protocol, which is the durable artefact (device profiles change between BACDoor versions; the wire format changes far more slowly).

```bash
# Decode the BACDoor serial link without guessing
sigrok-cli -d <your-la> --channels D0,D1 --config samplerate=1m \
  -P uart:baudrate=115200:rx=D0 -A uart
```

## 7.2 CANopen enumeration

Already covered in §3.2 — `candump` + `cansend` with standard SDO framing needs no ASI software at all.

## 7.3 Firmware readout

```bash
# If SWD is available and unprotected:
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg \
  -c "init; reset halt; dump_image asi_flash.bin 0x08000000 0x100000; shutdown"
```

A readout-protection error from OpenOCD is the expected outcome on a production BAC and is not a solvable problem without an invasive route you should not take on a customer unit.

# 8. Speed Limiter Derestriction

The speed limit in a BAC is a parameter, not a lock, but it may be **OEM-locked** — ASI supplies OEM-customised parameter sets where some fields are hidden or range-restricted in BACDoor. Unlocked/retail units expose:

| BACDoor tab | Field | Effect |
|---|---|---|
| Motor | `Max Speed`, `Motor max RPM`, `Speed sensor`, `Pole pairs` | The fundamental cap. Pole-pair count is what converts ERPM ↔ road speed, and it is the field most often set wrong on purpose |
| Motor → Limits | `Max Motor Current`, `Max Battery Current`, `Max Regen Current` | Power ceiling |
| Throttle | `Mode`, `Min/Max volts`, `Curve`, `Ramp` | Response shape |
| Brake | `Analog brake`, `Regen strength`, `Switch brake` | Regen feel |
| Protections | `Overvoltage`, `Undervoltage`, `FET temp`, `Motor temp` | Where it derates |

If the unit is OEM-locked, the practical escalation is CANopen: if the speed-limit object is present in the dictionary and writable via SDO (not just hidden in BACDoor's UI), you can set it over the bus regardless of the tool's restrictions. Enumerate first (§3.2), then test a write and **verify by reading back**:

```bash
# SDO write 2 bytes to object 0x2001 sub 0 at node 1, then read it back
cansend can0 601#2B0120000000FFFF          # write
cansend can0 601#40012000000000000         # read-back request
candump can0 -n 1                          # confirm the value stuck
```

The read-back is mandatory — a BAC will NACK (`0x80` in the response) or silently ignore writes to read-only objects, and assuming success is how people spend a day debugging a limiter that was never lifted.

# 9. Throttle & Power Tuning

ASI's throttle stack is comparable to VESC's: mode (linear / indexed / torque-based), voltage window with dead zones, an acceleration curve, and a separate ramp-down. Because BAC supports a **torque sensor input directly**, you can build a true torque-assist bike without an extra microcontroller — which is the main reason OEMs choose ASI over generic controllers.

The power path is: throttle → requested torque/current → current PI → FOC. Setting `Max Motor Current` therefore caps torque at all speeds, while `Max Battery Current` caps input power (and thus top-end draw). Derating is thermal: FET and motor NTC curves taper current before shutdown.

# 10. BMS & Charger Handshake Elimination

**A BAC can speak to a BMS over CANopen, but it does not need to.** The controller's own protections are voltage-based (overvoltage/undervoltage parameters in the Protections tab) and current-based (its three-shunt measurement). If no BMS appears on the CAN bus, the controller simply runs on its internal limits.

To run a third-party pack:

1. Set `Overvoltage` slightly below the charger's CV point (e.g. 58.0 V for a 14S pack charged to 58.8 V — give margin for regen).
2. Set `Undervoltage` at your cell floor (e.g. 3.0 V/cell → 42 V for 14S).
3. Leave CANopen node IDs for the BMS unconfigured, or simply don't wire a BMS.
4. If the OEM harness has a BMS-enable/interlock line, **identify it before bridging** — on some OEM builds the controller refuses to enable without a CAN heartbeat from the OEM BMS. Test: with a 2-wire pack and no CAN, does it spin? If yes, there is no interlock. If no, sniff CAN (`candump can0`) while the OEM system runs and look for the periodic frame the controller expects, then replay it with `cansend`.

That last point is the only real "handshake elimination" work in the ASI world, and it is confined to OEM-customised units.

# 11. Third-Party Battery Support

| Constraint | Value |
|---|---|
| Voltage | model-dependent; BAC500 ~ 48–72 V, BAC800 ~ 72–84 V, BAC2000 higher |
| Current | `Max Battery Current` field; hardware-limited by FETs/shunts |
| Chemistry | anything — set OV/UV per cell |
| Connector | 2 wires unless you add a CAN BMS |
| Data | CANopen BMS optional; some OEM builds require it |

Retail ASI units take any pack within the voltage window. OEM units may additionally require a heartbeat frame — see §10.

# 12. Third-Party Charger Support

Not in the charge path. Same CC/CV-to-the-pack model. The one ASI-specific consideration is **regen into the pack**: `Max Regen Current` and `Overvoltage` must be set so regen brakes taper before the pack's limit, otherwise a regen event on a full pack trips the overvoltage protection mid-ride. Chargers remain generic.

# 13. Full Install & Use Manual

## 13.1 Bench bring-up

```
1. Confirm the model and hardware revision from the label.
2. Obtain the matching BACDoor device profile from ASI support for that revision.
3. Wire USB-RS232 (TX/RX/GND). Power the controller from a current-limited supply.
4. BACDoor → Connect → Read All → File → Export Parameters (save this BEFORE editing).
5. Motor → run the auto-detect / commissioning sequence. Motor must be free to rotate.
6. Save.
```

## 13.2 Configure

```
Motor tab      : pole pairs, max RPM/speed, sensor type (hall/encoder/sensorless)
Limits tab     : Max Motor Current, Max Battery Current, Max Regen Current
Throttle tab   : mode, min/max volts, dead zones, curve, ramp
Brake tab      : analog regen %, switch brake
Protections    : OV, UV, FET temp taper, Motor temp taper
Communications : CANopen node ID, baud (500k typical), PDO mapping, heartbeat
```

## 13.3 First ride

Start at ~50 % current. Verify brake cut-off and regen direction before trusting the ride. Read the fault log after the first run; BAC controllers record the exact protection that tripped, which is far better diagnostics than the KT/VOTOL blink codes.

## 13.4 Backup / restore

```bash
# Keep the exported parameter file under version control — it is your rollback
cp params_2026-11-28.xml ~/ebike/asi/bac800_unit01/
git -C ~/ebike/asi add . && git -C ~/ebike/asi commit -m "BAC800 baseline"
```

# 14. Tools & Software

| Tool | Role |
|---|---|
| **BACDoor** | Official configuration tool (serial) — Read/Write/Export/Import parameters |
| **ASI CAN Setup, Configuration and Communication v2** | CANopen mapping & object dictionary conventions |
| **`support.acceleratedsystems.com`** | Documentation portal (BAC6 → software_configuration → bacdoor / communication) |
| **`candump` / `cansend` / `canbusload`** (can-utils) | CANopen enumeration and replay |
| **SocketCAN** (`ip link set can0 type can bitrate 500000`) | Linux CAN stack for a USB-CAN dongle |
| **candleLight / PEAK PCAN / Kvaser** | CAN interfaces |
| **`sigrok-cli` + logic analyser** | Capture the BACDoor serial protocol |
| **`python-canopen`** | Higher-level CANopen client once the dictionary is known |
| **OpenOCD + ST-Link** | SWD readout where protection allows |

# 15. ASCII Diagrams

## 15.1 CANopen SDO exchange

```
  PC / tester                            BAC (node 1)
      │                                       │
      │  0x601  40 00 20 00 00 00 00 00       │  read object 0x2000:0
      ├──────────────────────────────────────►│
      │                                       │
      │  0x581  4B 00 20 00 00 <d0> <d1> 00   │  2-byte value
      │◄──────────────────────────────────────┤
      │                                       │
      │  0x601  2B 01 20 00 00 FF FF 00       │  write object 0x2001:0
      ├──────────────────────────────────────►│
      │  0x581  60 01 20 00 00 00 00 00       │  write ACK (0x60)
      │◄──────────────────────────────────────┤
```

## 15.2 Config vs vehicle bus separation

```
   [BACDoor]                    [CANopen vehicle bus]
       │                                 │
    RS-232                          CAN_H/CAN_L
       │                                 │
       ▼                                 ▼
  ┌───────────────────────────────────────────┐
  │              BAC CONTROLLER                │
  │  parameter store ←→ FOC control loop       │
  └───────────────────────────────────────────┘
        ▲                          ▲
        │                          │
   reconfig with                display, BMS,
   one USB cable                second motor
```

## 15.3 OEM interlock test

```
  Third-party 2-wire pack ──► BAC ──► motor spins? ──YES──► no interlock, done
                                      │
                                      NO
                                      ▼
                          candump can0 while OEM system runs
                                      │
                          look for the periodic frame the
                          controller expects (heartbeat/NMT)
                                      │
                                      ▼
                          replay with cansend → re-test
```

# 16. References

1. `https://support.acceleratedsystems.com/` — ASI support/documentation portal (BAC6 configuration, BACDoor, CANopen docs; some sections require a dealer login).
2. `https://support.acceleratedsystems.com/` — BACDoor tool documentation.
3. `https://support.acceleratedsystems.com/` — CANopen setup/configuration/communication (ASI CAN Setup v2 PDF).
4. `https://www.acceleratedsystems.com/` — vendor site, model line-up.
5. `https://ebikes.ca/product-info/grin-products/phaserunner.html` — Grin's ASI-based Phaserunner (lineage).
6. CiA 301 — CANopen application layer and communication profile (the standard ASI implements).
7. `https://github.com/canopen-python/canopen` — Python CANopen client.
8. `https://manpages.debian.org/bullseye/can-utils/candump.1.en.html` — can-utils.
