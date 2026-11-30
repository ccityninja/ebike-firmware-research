---
title: TSDZ2 (Tongsheng) — Firmware, Protocol & Derestriction Analysis
vendor: Tongsheng
mcu: STM8S105C6 (STM8, Cortex-M0-less; Harvard 8-bit)
bus: UART 9600 8N1 (TTL)
status: active-research
tags: [ebike, firmware, tsdz2, stm8, osf, uart]
---

# 1. Overview & Ecosystem

> **⭐ TL;DR (plain English):** The TSDZ2 (made by Tongsheng, also sold under many kit names) is a mid-drive e-bike motor and the most reverse-engineered one in the world, mainly thanks to one project: casainho's open-source firmware (OSF), now hosted by the `OpenSource-EBike-firmware` GitHub org. Its controller is an STM8S105C6 chip and it talks to the display over a simple UART serial line (a basic two-wire serial link, 9600 baud, 8N1) with fixed-format frames — the note gives a byte-by-byte breakdown of the motor-to-display messages, including how speed is encoded as a timing period rather than a speed value. There is no battery-management system (BMS) on the data bus and no charger handshake, so the "ecosystem" is just two power wires plus an enable line from the display. The original firmware is frozen, not dead: the OSF README says the project is no longer in development and points to swapping in a small cheap VESC controller, but the source is complete, thousands of units run it, and it remains the reference description of the stock protocol.

The TSDZ2 is a **torque-sensing mid-drive** drive unit sold under Tongsheng brand and rebadged under dozens of kit/marketing names. It is the single most reverse-engineered e-bike motor on Earth because of one project: **casainho's flexible Open Source Firmware (OSF)**, now under the `OpenSource-EBike-firmware` GitHub org.

| Generation | Controller | Motor | Notes |
|---|---|---|---|
| **TSDZ2 v1** (2016–2020) | `TSDZ2-Smart-EBike` target | 36V/48V, 250–750W | The OSF target. STM8S105. |
| **TSDZ2 v2** (2020+) | `TSDZ2_motor_controller_v2` repo | same mechanics | Different MCU/PCB; partially supported, less community coverage |
| **TSDZ2-B** (throttle version) | same | same | 8-pin LCD connector (adds 5V + analog throttle) |

Variants you will physically encounter: 36V 250W / 350W / 500W, 48V 500W / 750W, and "coaster brake" vs freewheel clutch versions. The controller PCB is inside the drive housing, thermally coupled to the motor flange.

**Critical status note (2024+):** the top-level OSF README now states *"This project is not in development anymore. Instead, the idea is to use a small cheap VESC and install it inside the TSDZ2 motor."* — the successor path is `opensourceebike.github.io` (ESP32-C3 high-level Python firmware + VESC). Treat OSF as **stable/feature-frozen**, not dead: thousands of units run it, the source is complete, and the protocol layer remains the reference for the stock firmware.

# 2. Module Communications Topology

```
                 ┌──────────────────────────────────────┐
                 │        TSDZ2 drive housing           │
                 │                                      │
  Battery + ────►│  ┌────────────┐   PWM 6x   ┌──────┐  │
  36/48V        │  │ STM8S105C6 │───────────►│ FETs │──┼──► 3-phase to motor
  Battery − ────►│  │  (UART0)   │            └──────┘  │
                 │  └─────┬──────┘                       │
                 │        │ 9600 8N1 TTL (5V)            │
                 │   TX ──┴── RX                            │
                 └────────┬─────────┬────────┬───────────┘
                          │         │        │
                   ┌──────▼──┐  ┌───▼───┐ ┌──▼──────┐
                   │ VLCD5 / │  │ Throttle│ │ Speed  │
                   │ VLCD6 / │  │ (hall, │ │ sensor │
                   │ XH18 /  │  │ SS49E) │ │ (reed, │
                   │ 850C /  │  └────────┘ │ 5V)    │
                   │ SW102   │             └─────────┘
                   └─────────┘
```

There is **no BMS on the data bus** and **no charger handshake**. The controller sees exactly two power wires plus switched battery via the LCD's enable line. That is the entire "ecosystem."

# 3. Bus Protocol — UART 9600 8N1

Both directions are single fixed-format frames repeated at a fixed rate. Byte-level, from `hurzhurz/tsdz2/serial-communication.md` (captured from the stock firmware):

### Motor → LCD (8 Hz, 9 bytes)

| Byte | Example | Meaning |
|---|---|---|
| 1 | `0x43` | Start byte |
| 2 | `0x00` | Battery level (0x00 ≈33V blinking → 0x0A ≥38V full on 36V) |
| 3 | `0x01` | Motor status flags |
| 4 | `0x51` | Torque sensor "tara" (zero reference, captured at power-on) |
| 5 | `0x51` | Torque sensor current value (applied force = byte5 − byte4) |
| 6 | `0x00` | Error code (`0x08` = undervoltage) |
| 7 | `0x07` | Speed sensor, LOW byte of 16-bit *period* |
| 8 | `0x07` | Speed sensor, HIGH byte |
| 9 | `0xF4` | Checksum = 8-bit sum of bytes 1–8 |

**Motor status flags (byte 3):** bit0 low-voltage · bit2 motor running (not at speed limit) · bit3 PAS/pedals spinning.

**Speed encoding — it is a period, not a speed.** Each unit ≈ **2.04 ms** between speed-sensor triggers (one wheel rotation). Standing still the motor sends `07 07` (0x0707 = 1799 ≈ 3.67 s). The LCD ignores anything >1750/0x6D6.

```python
# Decode speed from a captured 9-byte motor frame
def tsdz2_speed_kph(frame, wheel_inch=28):
    assert frame[0] == 0x43
    period_units = frame[6] | (frame[7] << 8)
    circumference_m = wheel_inch * 0.0254 * 3.14159265
    rps = (1.0 / (period_units * 0.00204))
    return rps * circumference_m * 3.6

f = bytes.fromhex("43 00 01 51 51 00 89 01 F4".replace(" ",""))
print(tsdz2_speed_kph(f))   # ≈ 10.0 kph
```

### LCD → Motor (15 Hz, 7 bytes)

| Byte | Example | Meaning |
|---|---|---|
| 1 | `0x59` | Start byte |
| 2 | `0x40` | Motor control flags |
| 3 | `0x00` | unused |
| 4 | `0x1C` | Wheel size in inches (0x1C = 28"); firmware default 0x1A = 26" |
| 5 | `0x00` | unused |
| 6 | `0x1B` | **Maximum speed in km/h** (0x1B = 27) |
| 7 | `0xD0` | Checksum = 8-bit sum of bytes 1–6 |

**Motor control flags (byte 2):** bit0 headlight · bit1 assist L2 · bit2 assist L3 · bit3 assist L4 · bit4 assist OFF · bit5 6 km/h walk mode · bit6 assist L1 · bit7 hidden sub-L1 assist.

**The single most important byte in the whole system is `byte 6` of the LCD→motor frame.** The stock controller **clamps any value below 0x0E (14) and substitutes 0x19 (25 km/h)**. Values 14–255 are honoured as the assist cut-off. That is the entire stock derestriction surface, and it is why "flash a fake LCD that sends 0xFA every 66 ms" works without touching the controller.

### Injecting a derestricted LCD (RP2040 / ESP32 bridge)

```python
# Runs on a Pico / ESP32 on a TTL UART at 9600 8N1, wired to orange(RX) / brown(TX) / black(GND)
import machine, time, ustruct
uart = machine.UART(0, baudrate=9600, tx=machine.Pin(0), rx=machine.Pin(1))

def lcd_frame(flags=0x40, wheel=28, max_kph=99):
    b = bytes([0x59, flags, 0x00, wheel, 0x00, max_kph])
    return b + bytes([sum(b) & 0xFF])

# 250 km/h is out of range for a byte; 0xFF is accepted by stock fw.
# 99 kph is the practical maximum and is already ~4x the EU limit.
while True:
    uart.write(lcd_frame(max_kph=99))
    time.sleep(0.066)     # 15 Hz
```

# 4. Firmware — casainho's OSF

| Repo | Purpose |
|---|---|
| `github.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike` | v1 controller firmware (the OSF) |
| `github.com/OpenSource-EBike-firmware/TSDZ2_wiki` | The documentation wiki — flashing, hardware, protocol, display support |
| `github.com/casainho/TSDZ2-Smart-EBike` | Original author's fork; historically the most complete branch |
| `github.com/OpenSourceEBike/TSDZ2_motor_controller_v2` | v2 hardware port |
| `github.com/hurzhurz/tsdz2` | Independent RE of stock fw: `serial-communication.md`, `pinout.md`, `programming.md`, `eeprom.md` |
| `github.com/stancecoke/BMSBattery_S_controllers_firmware` | OSEC — S06S/KT STM8 fw; shares STM8 toolchain/Java config tool lineage |

**What OSF changes versus stock:**

| Function | Stock | OSF |
|---|---|---|
| Speed cut-off | hard 25 km/h (byte6 floor of 14) | configurable, up to 255 km/h; "unlimited" via display menu |
| FOC | none (trapezoidal/6-step) | **field-oriented control** with configurable phase angle |
| Torque sensor | nonlinear, non-configurable | full 8-point torque curve, multiplier, "tara" auto-zero |
| Assist modes | 4 fixed levels | eMTB, power, torque, cadence, hybrid + configurable level count |
| Power limit | none exposed | watts limit, motor current limit, battery current limit |
| Battery | fixed 36V thresholds | configurable per-cell cutoffs, SOC table, Wh remaining |
| Walk assist | 6 km/h | configurable |
| Regen | none (no regen on TSDZ2 hw) | n/a |
| Display | VLCD5/VLCD6/XH18/850C/SW102 | same plus Bluetooth/eBike-Android app |

# 5. Hardware Details

Controller PCB is a small 2-layer board, roughly 55 × 40 mm, mounted on the motor's end plate. Key blocks:

- **MCU:** STM8S105C6T6 — 32 KB flash, 2 KB RAM, 1 KB EEPROM, 16 MHz max, SWIM debug.
- **Gate drive:** discrete bootstrap high-side + low-side drivers for 6 N-channel MOSFETs (typically 6 × TO-220 or DPAK, 60V class for 48V builds, 30–40 A rating).
- **Current sense:** shunt (single, DC-link) on v1 — this is why OSF's FOC is "simplified"/interpolated rather than phase-current FOC. The `KT36/48 ZWS` analogue has no phase sensor at all.
- **DC-DC:** buck to 5 V for MCU and 6 V for headlight.
- **Sensors:** 3 hall sensors in the motor (not user-accessible), pedal torque sensor (strain-gauge-derived, amplified by an on-board op-amp), external speed reed switch.

**Connector pinouts** (from `hurzhurz/tsdz2/pinout.md`, verified):

LCD connector (6-pin, female at motor):

| Colour | Dir | V | Function |
|---|---|---|---|
| black | — | — | GND / battery − |
| brown | OUT | 5V, ~5k pullup | **UART TX** (motor → display) |
| green | OUT | ≈36V | V_BATT / battery + |
| orange | IN | 5V, ~5.5k | **UART RX** (display → motor) |
| purple | IN | 5V, ~9.5k | brake switch / motor cutoff (active LOW) |
| white | IN | ≈V_BATT | controller enable (active HIGH) |

Speed-sensor connector (6-pin, male at motor) — **this is also the programming header**:

| Colour | Dir | V | Function |
|---|---|---|---|
| black | I/O | 5V, ~48k | **SWIM** |
| brown | I/O | 5V | **V_MCU** (programmer supply) |
| green | OUT | ≈6V | V_HEADLIGHT |
| orange | — | — | GND |
| purple | IN | 5V, ~10.5k | **RST** |
| white | IN | 5V, ~8k | speed sensor (active LOW) |

> Note: the Y-splitter bundled with some motors does **not** carry the black/purple SWIM/RST pins — you need the bare speed-sensor plug.

# 6. MCU & Chipset

**STM8S105C6T6** — STMicroelectronics. 8-bit STM8 core (Harvard, 3-stage), 16 MHz internal RC (16 MHz HSI) or external crystal. 
- Flash 32 KB (10k write cycles), RAM 2 KB, EEPROM 1 KB (300k cycles).
- Peripherals used: TIM1 (6-channel advanced timer → complementary PWM with dead-time), ADC1 (torque, battery voltage, temperature), UART1 (LCD), TIM2 (speed capture), AWU.
- Debug: **SWIM** (Single Wire Interface Module) — one wire + RST + VCC + GND. No JTAG.

Because flash is only 32 KB and OSF needs more than the stock image, the documented trick is to **declare the device as STM8S105x6** in STVP even though the physical part is x4 — the silicon is the same, only the catalogue part number differs by flash size, and the x6 setting allows writing past the x4 boundary.

# 7. Debug & Extraction

Two routes: **read out stock** (for analysis / rollback), and **flash OSF**.

## 7.1 Wiring ST-Link V2 (or clone) to the speed-sensor plug

```
  ST-Link V2 (clone, 20-pin or 4-pin dongle)
   ┌──────────┐
   │  SWIM ●──┼──── black   (speed-sensor plug)
   │  3.3V ●──┼──── brown   (V_MCU)
   │   GND ●──┼──── orange  (GND)
   │   RST ●──┼──── purple  (optional but recommended)
   └──────────┘
```

*"DISCONNECT BATTERY WHILE PROGRAMMING."* Cable ≤ 20 cm. SWIM lines are noise-sensitive; a long lead produces `Error on Option Bytes` or silent no-connect.

## 7.2 Read and back up the stock firmware

Using ST's own toolchain (works under Wine on Linux, natively on Windows):

```bash
# Install STVP (ST Visual Programmer) — part of STVD/ST toolset
# Windows path: C:\Program Files (x86)\STMicroelectronics\st_toolset\stvp\STVP_CmdLine.exe

# From the STVP install dir, dump FLASH, EEPROM and OPTION BYTE separately.
# Do this THREE TIMES and diff — SWIM readback errors are common.
STVP_CmdLine.exe -BoardName=ST-LINK -Port=USB -ProgMode=SWIM -Device=STM8S105x6 \
    -FileProg=stock_flash_1.bin -no_loop=1 -no_verif=0 -verbose=1

STVP_CmdLine.exe -BoardName=ST-LINK -Port=USB -ProgMode=SWIM -Device=STM8S105x6 \
    -FileProg=stock_eeprom_1.bin -MemOpts=EEPROM -no_loop=1 -verbose=1
```

```bash
# Confirm reads are deterministic before you trust the backup
cmp stock_flash_1.bin stock_flash_2.bin && cmp stock_flash_2.bin stock_flash_3.bin \
  && sha256sum stock_flash_*.bin
```

## 7.3 OpenOCD alternative (Linux, no STVP)

There is no official OpenOCD SWIM target for STM8 in mainline, but `openocd-stm8` forks and `stm8flash` cover it. `stm8flash` is the cleanest Linux path and talks to an ST-Link directly:

```bash
sudo apt install stm8flash        # or build from https://github.com/vdudouyt/stm8flash

# Read flash (32 KB) — note device string, not part number
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_flash.bin

# Read EEPROM (1 KB)
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_eeprom.bin -s eeprom
```

If `stm8flash` reports `SWIM error [30006]`, re-check the 20 cm cable rule and that V_MCU is actually being supplied by the programmer.

## 7.4 Build and flash OSF

The OSF repo is SDCC-based, driven by a Java config tool and a `.bat`/Makefile pair:

```bash
git clone https://github.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike.git
cd TSDZ2-Smart-EBike/src/controller

# Requires SDCC >= 3.9 (4.x also works) and Java 8+ for the config tool
sudo apt install sdcc openjdk-17-jre

# Configure: run the Java tool, or edit main.h directly
java -jar ../../tools/TSZD2_configurator/TSZD2_configurator.jar

# Build
make            # produces main.ihx (Intel HEX)
sdcc --version  # confirm toolchain
```

```bash
# Flash the built image
stm8flash -c stlinkv2 -p stm8s105c6 -w main.ihx
```

OSF also requires **option-byte programming** on some builds (to set the reset vector behaviour and protect settings). In STVP this is the `OPTION BYTE` tab; from CLI, `stm8flash -w OptionBytes.ihx -s opt` with the repo's option-byte image. Get this wrong and the MCU bricks into a reset loop — recoverable only by SWIM option-byte rewrite, which fortunately does not require an unlocked part.

**Known-good build targets** in the repo (`src/controller/Makefile`): `TSDZ2` (VLCD5/6), `TSDZ2_860C`, `TSDZ2_SW102`, `TSDZ2_850C`, `TSDZ2_XH18`, `TSDZ2_KT_LCD3`. Display choice is a compile-time define — you flash the same hardware differently per display.

# 8. Speed Limiter Derestriction

Three independent layers, in order of effort:

**(a) Display byte only — no flashing.** Send `0x1B`→`0x63` (99) in byte 6 of the LCD→motor frame. The stock controller honours it because its floor is 14 and its ceiling is unvalidated. Implement with an RP2040/ESP32 piggyback between the display cable and the motor (see §3 code). Physically: cut brown/orange, splice your board in.

**(b) EEPROM parameters — no flashing.** `hurzhurz/tsdz2/eeprom.md` documents the config block. Wheel size, max speed and low-voltage cutoffs live there. Direct EEPROM writes are possible over SWIM without touching flash.

**(c) OSF flash — the definitive route.** After flashing, the speed limit is a display-menu parameter with no artificial floor. The `max speed` EEPROM field accepts up to 255; in practice the motor's own back-EMF limits you (TSDZ2 tops out ~45 km/h at 48V with the stock winding).

```bash
# After flashing OSF, set via the display (VLCD5: hold <+><-> ... see wiki),
# or write the EEPROM block directly and re-verify:
stm8flash -c stlinkv2 -p stm8s105c6 -r eeprom_verify.bin -s eeprom
xxd -g1 eeprom_verify.bin | head -8    # confirm the max-speed byte
```

**Physical ceiling warning:** the TSDZ2 blue gear (nylon) and the 36V winding are the real limits. Derestricting past ~40 km/h sustained will destroy the blue gear in tens of km. The metal-gear upgrade is the prerequisite, not the firmware.

# 9. Throttle & Power Tuning

TSDZ2 is **torque-first**; the throttle (on -B variants) is an auxiliary input. In OSF the tuning surface is:

| Parameter | Effect |
|---|---|
| `Torque sensor ADC offset / max` | normalises the `tara` and full-scale bytes; get these wrong and assist is either dead or full-power at a touch |
| `Torque multiplier` | overall assist gain |
| `Assist level ×` (per level) | 0–255 per level, in "assist mode" units |
| `Motor acceleration` | ramp in ms; too low = jerky, too high = laggy |
| `Motor current limit` (A) | hard phase-current cap |
| `Battery current limit` (A) | protects the pack and the DC-link shunt |
| `Battery power limit` (W) | soft cap used by the "power" assist mode |
| `Street mode` | second parameter set, toggled by a key combo — lets you hand a legal-configured bike over and keep the fast map hidden |

The throttle ADC is 8-bit over a 0–5 V hall (SS49E on -B). Because the torque sensor and throttle share the same ADC scan, an undersized filter cap on Vref shows up as throttle jitter that the torque loop then amplifies — a real, reproducible field fault.

# 10. BMS & Charger Handshake Elimination

**There is nothing to eliminate.** This is the single biggest advantage of TSDZ2 over Bosch/Shimano/Bafang-CAN systems.

- The controller's only battery input is **DC voltage on the green wire + GND**. It measures that voltage through a divider, compares against per-cell thresholds in EEPROM, and cuts back power then stops.
- **No SMBus/I2C/CAN/1-Wire runs to the pack.** No authentication. No "battery not recognised" state.
- The LCD's **white wire** is the controller enable (active HIGH, ≈V_BATT). The LCD pulls it up; the controller powers down when it drops. Nothing about this is battery-specific.
- Charging is entirely out-of-band: the charger connects to the pack's own B+/B−, with the pack's BMS doing cell balancing. The TSDZ2 is not in the loop, so **any charger matched to your pack's chemistry and voltage works**, and any pack that can deliver the current works.

Voltage thresholds live in EEPROM (`hurzhurz/tsdz2/eeprom.md`). Setting them for a 13S (48 V nominal) or 14S (52 V) pack is a config change, not a firmware hack.

# 11. Third-Party Battery Support

Any pack meeting these constraints drops in:

| Constraint | Value | Reason |
|---|---|---|
| Voltage | 24–52 V (stock); OSF supports wider with config | 60 V+ FETs, but DC-DC and caps are the limit |
| Continuous discharge | ≥ 15 A (250–350 W), ≥ 25 A (500–750 W) | DC-link shunt + firmware current limit |
| Chemistry | Li-ion NMC/NCA, LiFePO4 with adjusted cutoffs | Thresholds are configurable |
| Connector | XT60 / XT90 / Anderson | No data pins needed — **this is the point** |

**Nothing on the pack needs to talk to the motor.** A generic 48 V 20 Ah pack with an XT60 and its own BMS is fully compatible. The only wiring task is green→B+ and black→B− plus the LCD enable.

# 12. Third-Party Charger Support

The charger never touches the motor. Requirements are purely electrical:

- Correct **CC/CV** voltage for the pack (e.g. 54.6 V for 13S, 58.8 V for 14S).
- Current ≤ the pack's rated charge current.
- Correct connector polarity — TSDZ2 kits commonly ship with a **3-pin "Rosenberger"/XLR-style** charge port on the battery cradle, or a barrel/XT60 depending on vendor. Match the pack, not the motor.

Because there is no handshake, a generic 54.6 V 2 A/4 A charger with the right plug charges any 13S pack on the bike. This is precisely what makes TSDZ2 the easiest platform in this entire study to run on non-OEM power.

# 13. Full Install & Use Manual

## 13.1 Hardware prep

1. Remove the drive unit from the bike; remove the controller cover (4–6 Torx).
2. **Disconnect the battery.** Verify 0 V on the green wire.
3. Locate the speed-sensor plug (6-pin male, exits near the chainstay). Confirm the Y-splitter does **not** block black/purple — if it does, replace with a bare plug.
4. Build a ≤20 cm adapter: ST-Link SWIM→black, V_MCU→brown, GND→orange, RST→purple.

## 13.2 Backup

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_flash.bin
stm8flash -c stlinkv2 -p stm8s105c6 -r stock_eeprom.bin -s eeprom
sha256sum stock_flash.bin stock_eeprom.bin | tee backup.sha256
```
Repeat twice and `cmp`. Three identical reads before you write anything.

## 13.3 Build

```bash
sudo apt install sdcc openjdk-17-jre make
git clone https://github.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike.git
cd TSDZ2-Smart-EBike/src/controller
# select display in Makefile: -DTSDZ2_860C / -DTSDZ2_VLCD6 / ...
make
ls -l main.ihx
```

## 13.4 Flash

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -w main.ihx
stm8flash -c stlinkv2 -p stm8s105c6 -r verify.bin
cmp verify.bin <(srec_cat main.ihx -intel -o - -binary) && echo "FLASH OK"
```

If you used STVP instead: `-Device=STM8S105x6` (not x4), `FileProg=main.ihx`, `Program`→`Verify`→`Option Byte`.

## 13.5 Post-flash commissioning

1. Reconnect battery, power the display. It should show OSF firmware version on boot.
2. Enter config: hold `<`+`>` for ~2 s after power-on → menu.
3. Set wheel circumference, speed limit, battery cells/chemistry, torque curve.
4. Ride in a controlled area: check assist at each level, check throttle, check the cutoff with the brake (purple wire, active LOW).
5. Re-check the brake cutoff *before* road use. A mis-wired purple wire is the classic OSF "runs away from me" failure.

## 13.6 Rollback

```bash
stm8flash -c stlinkv2 -p stm8s105c6 -w stock_flash.bin
stm8flash -c stlinkv2 -p stm8s105c6 -w stock_eeprom.bin -s eeprom
```

# 14. Tools & Software

| Tool | Role |
|---|---|
| **ST-Link V2** (or clone) | SWIM programmer/reader |
| **stm8flash** (`vdudouyt/stm8flash`) | Linux/Mac CLI flasher — recommended |
| **STVP / STVP_CmdLine** | ST's official programmer (Windows/Wine) |
| **STVD** | ST's IDE, source of the option-byte UI |
| **SDCC** ≥ 3.9 | OSF compiler |
| **Java 8+** | OSF configurator tool |
| **`hurzhurz/tsdz2`** | Protocol, pinout, EEPROM docs |
| **`OpenSource-EBike-firmware/TSDZ2_wiki`** | Flashing, hardware, display matrix |
| **open-APT / `cakebomb999/open-apt-flash`** | Display-side flashing protocol for APT-family displays used in some builds |
| **`opensourceebike.github.io`** | Successor VESC + ESP32-C3 approach |

# 15. ASCII Diagrams

## 15.1 Frame structure & checksum

```
MOTOR → LCD (8 Hz)
┌────┬────┬────┬────┬────┬────┬────┬────┬────┐
│0x43│BATT│FLAG│TARA│TORQ│ERR │SPD │SPD │SUM │
│    │    │    │    │    │    │Lo  │Hi  │    │
└────┴────┴────┴────┴────┴────┴────┴────┴────┘
  1    2    3    4    5    6    7    8    9

LCD → MOTOR (15 Hz)
┌────┬────┬────┬────┬────┬────┬────┐
│0x59│FLAG│ -- │WHEL│ -- │MAX │SUM │
│    │    │    │ in │    │kph │    │
└────┴────┴────┴────┴────┴────┴────┘
  1    2    3    4    5    6    7
                       ▲
                       └──── THE derestriction byte (14..255)
SUM = (sum of preceding bytes) & 0xFF
```

## 15.2 Derestriction piggyback

```
      LCD ──brown(TX)──┐
                        ├──[Pico/ESP32 UART]──▶ regenerate frame with MAX=99
      LCD ──orange(RX)─┘
                          motor sees a valid 0x59 frame at 15 Hz
```

## 15.3 Power topology — no handshake

```
 BATTERY PACK                 TSDZ2                  CHARGER
 ┌─────────┐   B+ (green)  ┌─────────┐          ┌──────────┐
 │ cells   ├───────────────┤ DC link │          │ CC/CV    │
 │ + own   │   B− (black)  │  divider│          │ 54.6 V   │
 │   BMS   ├───────────────┤ → ADC   │          └────┬─────┘
 └────┬────┘               └────┬────┘               │
      │                         │                    │
      └────────── XT60 ─────────┘      pack charge port (out of band)
                (2 wires, 0 data)
```

# 16. References

1. `https://github.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike` — OSF firmware, v1.
2. `https://raw.githubusercontent.com/OpenSource-EBike-firmware/TSDZ2-Smart-EBike/master/README.md` — "this project is not in development anymore… use a small cheap VESC".
3. `https://github.com/casainho/TSDZ2-Smart-EBike` — original author's fork.
4. `https://github.com/OpenSource-EBike-firmware/TSDZ2_wiki/wiki` — flashing, hardware, displays.
5. `https://github.com/OpenSource-EBike-firmware/TSDZ2_wiki/wiki/Flash-the-firmware-on-TSDZ2`.
6. `https://raw.githubusercontent.com/hurzhurz/tsdz2/master/serial-communication.md` — byte-level UART protocol (quoted in §3).
7. `https://raw.githubusercontent.com/hurzhurz/tsdz2/master/pinout.md` — LCD and speed-sensor pinouts.
8. `https://raw.githubusercontent.com/hurzhurz/tsdz2/master/programming.md` — ST-Link/SWIM procedure.
9. `https://raw.githubusercontent.com/hurzhurz/tsdz2/master/eeprom.md` — EEPROM layout.
10. `https://www.st.com/resource/en/datasheet/stm8s105c6.pdf` — MCU datasheet.
11. `https://github.com/OpenSourceEBike/TSDZ2_motor_controller_v2` — v2 hardware.
12. `https://opensourceebikefirmware.bitbucket.io/development_tsdz2/About_Tongsheng_TSDZ2_mid_drive_motors--LCD_-_VLCD5.html` — error codes / display docs.
13. `https://opensourceebike.github.io` — successor VESC + ESP32-C3 platform.
14. `https://github.com/vdudouyt/stm8flash` — Linux SWIM flasher.
15. `https://github.com/cakebomb999/open-apt-flash` — display flasher protocol.
16. `https://endless-sphere.com/forums/viewtopic.php?f=30&t=93818` — STM8S105x6 device-selection workaround discussion.
