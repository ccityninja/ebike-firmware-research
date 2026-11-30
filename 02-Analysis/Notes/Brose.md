# Brose eBike Drive System — Firmware & Hardware Hacking Reference

> Authorized security research · Obsidian vault: `01-Research/eBike-Firmware/02-Analysis/Notes/`
> Companion document: [[02-Analysis/Notes/Bosch]]
> Scope: Brose Drive S / Drive T / Drive C / Drive S-Mag, Specialized 1.x / 2.x / 3.1 and SL motors, and the Specialized TCU / MasterMind TCU.
> **Headline result: Brose is the one major platform where a full drive-unit firmware dump has been publicly demonstrated and published.**
> **⭐ TL;DR (plain English):** Brose is the brand where serious firmware work is actually possible. Unlike Bosch, its motor uses an older 16-bit microcontroller (a small computer chip — here a Motorola/Freescale MC9S12XEQ512) rather than a modern one with strong built-in protection, and its copy-protection can be defeated with the same cheap programming tools people use to read car engine computers (VVDI-Prog, X-Prog, UPA-USB). The firmware has been fully copied out and confirmed by three separate programmers, and a public data file describing its messages on the CAN bus exists. Because Brose ships the same circuit board across its whole motor range and only the firmware decides whether a unit is 25 km/h or 45 km/h, a 45 km/h "S-Pedelec" image can be cloned onto a slower unit, or its tuning maps edited. Brose also has a documented 5-volt signal trick that lets third-party chargers work, and Specialized-branded bikes (Levo etc.) add their own control unit (TCU) on top, which is a separate attack target. The note does not claim battery authentication is solved.

---

## 0. Executive summary — Brose vs Bosch, in one table

| Dimension | Bosch | Brose |
|---|---|---|
| Drive-unit MCU publicly identified | ❌ No | ✅ **Motorola/Freescale MC9S12XEQ512** (HCS12X) |
| Drive-unit firmware dump published | ❌ No | ✅ **Yes** — dumped, cross-verified with 3 programmers |
| Bootloader protection defeated | ❌ No public result | ✅ **MCU unlocked** with VVDI-Prog / X-Prog / UPA-USB |
| Cross-model firmware clone | ❌ No | ✅ **Demonstrated**: Alu-S firmware cloned onto an Alu-T unit |
| CAN DBC file public | ❌ No | ✅ **Yes** — 250 kbps Extended CAN, published DBC |
| TCU flash dumped | ❌ No (n/a) | ✅ **STM32F105 RDP bypass** via FPB/reboot (PicoPwner) |
| Speed-limit location known | Compiled into BDU fw; region profile | **Tuning/calibration maps in MCU flash** (WinOLS-readable) |
| BMS authentication | CAN challenge-response, unsolved | CAN challenge-response; **BES2-class bikes accept OEM-BMS transplants**; Specialized Levo **also** has a **5 V charger-ID** |
| Third-party charger | 5 V sense-line bypass works | ✅ **5 V Rosenberger signal pin — documented, commercially exploited** |

**The key strategic point:** Brose's motor controller is a **16-bit automotive HCS12X**, not a modern Cortex-M with secure boot. Its read-out protection is *programmer-bypassable with the same tools used to read car ECUs*, and because Brose ships **one PCB across the whole motor range**, firmware is portable between models. That is why Brose is the correct primary target for anyone serious about drive-unit firmware, and why Bosch is not.

---

## 1. Overview & ecosystem

### 1.1 Motors and their OEMs

Brose is a tier-1 supplier; the motor is sold under the Brose name and under Specialized's own naming. **Specialized is the dominant Brose customer** and adds its own firmware/TCU layer on top.

| Brose part (code) | Specialized name | Assist | Nominal | Notes |
|---|---|---|---|---|
| Drive (S) / **C97272-100** | Specialized 1.2 | 25 km/h | 250 W | Early Levo/Kenevo/Como/Vado |
| Drive S / **C91143-200** | Specialized 1.3 | 25 km/h | 250 W | — |
| Drive S Mag | Specialized **2.1** | 25 km/h | 250 W | Magnetic gearing, quiet |
| Drive S Mag (later) | Specialized **2.2** | 25 km/h | 250 W | Current full-fat |
| Drive T | (various OEM) | 25 km/h | 250 W | Touring |
| Drive C | (various OEM) | 25 km/h | 250 W | City |
| **C97292-100** | Specialized US 45 km/h variant | **45 km/h** | 250 W | **The S-Pedelec image everyone wants** |
| **C97292 Alu-TF** | S-Pedelec | **45 km/h** | 250 W | Higher-speed Brose variant |
| Specialized **SL 1.1 / SL 1.2** | Levo SL / Kenevo SL | 25 km/h | 240–320 W | Lightweight, different platform |

Sources:
- Brose motor variant identification and clone work: https://mhhauto.com/printthread.php?tid=546419
- Specialized motor naming (2.1 / 2.2 / SL) and Brose provenance: https://www.emtbforums.com/threads/spec-can-see-if-derestricted.28169/
- Levociraptor compatibility matrix by motor (2.1, 2.2, SL 1.1, SL 1.2, 3.1): https://www.crobikes.com/products/levociraptor-gen-4
- MBIQ-P compatibility list (Drive S / 1.2, Drive S / 1.3, Drive S Mag / 2.1): https://en.ebiketuningshop.com/products/mbiq-p-fuer-brose-specialized-levo-mbiq-p-tuning-modul-zum-entsperrren-von

### 1.2 The critical architectural fact

> *"I suspected that the Motor range Brose sells all use a common motor control PCB and 'different' models were just purely software differences. I purchased a second hand motor Alu-T drive (C91143-200) dumped the firmware and have successfully cloned my motor into this model."*
> — MHH Auto, Brose E-bike Motor CAN hacking and Firmware

That is a **confirmed** result from a researcher who did it: **one PCB, model identity lives in PFlash/DFlash.** This has enormous consequences:

```
┌─────────────────────────────────────────────────────────────────┐
│  BROSE PLATFORM REALITY                                         │
│                                                                 │
│   Alu-S (C97272)  ┐                                             │
│   Alu-T (C91143)  ├──▶ SAME PCB ──▶ identity in FLASH ──▶ model │
│   Alu-TF (C97292) ┘     + same MCU    (PFlash code, DFlash       │
│                                        cal/tuning maps)         │
│                                                                 │
│  ⇒ Dump a 45 km/h S-Pedelec image, flash it onto a 25 km/h unit │
│  ⇒ OR edit the tuning maps in your own dump (WinOLS)           │
└─────────────────────────────────────────────────────────────────┘
```

### 1.3 Displays / TCUs

Specialized's controller is the **TCU** (top-tube control unit). Generations:

| TCU | Era | MCU | Diagnostic access |
|---|---|---|---|
| SBC-D03 | 2019–2021 Levo | **STM32F105** | USB via TCU; SWD on board; **RDP bypass published** |
| MasterMind TCU | 2022+ (Gen3) | — | USB / dealer |
| MasterMind T3 | 2025+ (Levo G4, Vado 3) | — | USB / dealer; used with Brose **3.1** motor |

- TCU reverse engineering (STM32F105, RDP, PicoPwner): https://maxammann.org/posts/2026/08/specialized-tcu
- Levo TCU protocol from an SBC-D03 bike: https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/README.md
- MasterMind T3 pairing with Brose 3.1: https://site.levociraptor.com/gen-4

---

## 2. Module communication topology

### 2.1 Bus physical/electrical layer (confirmed)

> *"The system uses a **250 kbps Extended CAN bus** and the communication is between the **Display → Motor → battery**."*
> — MHH Auto, Brose thread

**Extended CAN** = 29-bit identifiers, not Bosch's 11-bit. This is a genuinely different profile and matters when you configure your adapter.

```
                     SPECIALIZED / BROSE CAN  (250 kbps, 29-bit EXT)
        ┌──────────────────────────────────────────────────────────────┐
        │                                                              │
   ┌────▼─────┐        ┌─────────────┐        ┌──────────────┐        │
   │   TCU /  │        │   MOTOR     │        │   BATTERY    │        │
   │ MasterMind│◀──────▶│  CONTROLLER │◀──────▶│   BMS        │        │
   │ (STM32F105│        │ (MC9S12XEQ512│       │ + cells      │        │
   │  on SBC-  │        │  HCS12X)    │        │              │        │
   │  D03)     │        │             │        │              │        │
   │ USB diag  │        │ speed input │        │ charge port  │        │
   └────┬──────┘        └──┬───────┬──┘        └──────┬───────┘        │
        │                   │       │                  │               │
   ┌────▼───────┐    ┌──────▼───┐  │            ┌─────▼──────┐        │
   │ Handlebar  │    │ Speed    │  │            │ Charge port │        │
   │ remote     │    │ sensor   │  │            │ 5 V ID pin  │        │
   │ (wake,     │    │ (reed /  │  │            └─────┬───────┘        │
   │  assist)   │    │  hall)   │  │                  │               │
   └────────────┘    └──────────┘  │            ┌─────▼───────┐        │
                                   │            │  Charger    │        │
   Wake: 12 V switched supply,     │            │ (Rosenberger│        │
   separate wake line near pack V  ▼            │  -class)    │        │
                              Torque/cadence    └─────────────┘        │
                              sensors                                │
        └──────────────────────────────────────────────────────────────┘
```

Confirmed pinout documentation: bike, handlebar-remote and **battery CAN contacts**, with mating-face drawings —
https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/hardware/pinouts.md

### 2.2 Power/wake architecture (needed for bench work)

- The TCU runs from the bike's **switched 12 V supply** via a buck converter; that supply is **off while the bike sleeps**.
- A **separate wake line** can sit near **pack voltage (36 V)** and is **not** used to power the controller. Wake is triggered by a momentary button through a 10 kΩ resistor.
- Bus **termination** is defined in the hardware schematic.

https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/README.md

---

## 3. Bus protocols

### 3.1 CAN profile

| Parameter | Value | Source |
|---|---|---|
| Bit rate | **250 kbit/s** | MHH Auto |
| Frame format | **Extended (29-bit IDs)** | MHH Auto |
| Nodes | Display/TCU, Motor, Battery | MHH Auto |
| DBC available | ✅ published, cross-model | MHH Auto (attachment) |
| Charge-port ID | **5 V on a signal pin** | Grin / ebikes.ca |

Configure your interface accordingly:

```bash
sudo ip link set can0 up type can bitrate 250000
# Extended frames are the norm here — do not filter with 11-bit masks:
candump -tz can0 | tee brose_bus.log
cansniffer -c can0                       # watch ID/byte change patterns
```

### 3.2 "There is no official DBC file for e-bikes — anywhere"

The researcher's own words, and the reason the published DBC matters: https://mhhauto.com/printthread.php?tid=546419

### 3.3 Specialized Levo TCU protocol (documented in detail)

A separate, well-documented reverse-engineering effort on a **2021 Turbo Levo with SBC-D03 TCU** covers:

- **startup sequence**
- **assist profiles** (Eco / Trail / Turbo)
- **Walk mode**
- **telemetry** (battery % from CAN — validated against the Specialized app)
- **counters, check bytes, shutdown**

Implementation: **portable C + Python encoder/decoder + DBC + startup and diagnostic sequencers.**

```
Message layout / examples / timing / unknowns:
  https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/docs/can-protocol.md
Protocol code (C, Python, DBC):
  https://github.com/setha-maker/levo-tcu-protocol/tree/HEAD/protocol
Pinouts:
  https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/hardware/pinouts.md
```

Build and self-test the protocol code offline:

```bash
cc -std=c11 -Iprotocol examples/encode_turbo.c protocol/levo_protocol.c -o /tmp/encode-turbo
/tmp/encode-turbo
python3 tools/test.py
```

**Explicit scope statement from the authors** (important for calibrating expectations): this is *"not a complete Specialized protocol specification, a universal replacement TCU, a motor firmware flash, or a speed-limit unlocker."*

- Repo: https://github.com/setha-maker/levo-tcu-protocol
- OpenTCU bus decoding research: https://raw.githubusercontent.com/ReadieFur/OpenTCU/research/Documentation/BusDecoding.md

### 3.4 Check bytes — the anti-injection feature you must implement

The Levo protocol documents **check bytes** on messages. If you are injecting or replaying frames (e.g. a replacement TCU, a speed-signal emulator, or a BMS emulator), **you must recompute the check byte** or the receiving node discards the frame. This is the most common failure mode for hobbyist Brose/Levo work. The encoder in `levo-tcu-protocol/protocol/` implements it.

---

## 4. Firmware details ★

This is where Brose is genuinely unlocked.

### 4.1 The demonstrated extraction

Full quote, because the specifics matter:

> *"The motor controller on my motor uses a **motorola MC9S12XEQ512 MCU** and having all the hardware (**VVDI-prog, X-prog & Upa-USB**) to dump the firmware at hand allowed me to **unlock the MCU**, dump and analyse it via **3 different programmers for comparison** and to confirm the reads were good."*
>
> *"I purchased a second hand motor Alu-T drive (C91143-200) dumped the firmware and have **successfully cloned my motor into this model**."*
>
> *"the **Dflash and Pflash** files from the MCU show clear signs of **calibrations tables and maps within WinOLS**."*

Source: https://mhhauto.com/printthread.php?tid=546419

### 4.2 What that tells you technically

| Fact | Implication |
|---|---|
| **MC9S12XEQ512** | Freescale/NXP **HCS12X** 16-bit core, 512 KB flash, XGATE coprocessor |
| **PFlash / DFlash split** | PFlash = program code; DFlash = calibration/tuning data (EEPROM-emulation area) |
| **Calibration tables visible in WinOLS** | The tuning data is in a **known automotive-ECU format**; WinOLS + A2L-style map discovery applies directly |
| **Unlocked with VVDI-Prog / X-Prog / UPA-USB** | The HCS12X **security byte / secured-flash** was defeated with commodity car-ECU tools |
| **3 programmer cross-check** | Read verification methodology is documented — replicate it |
| **Cross-model clone succeeded** | Firmware is portable; a 45 km/h image can be moved to a 25 km/h unit |

The **HCS12X security model** is the thing being defeated: a `FSEC`-style security register protects flash reads until erased, unless the MCU is in a state/attack window that permits bypass. The exact mechanism used by each programmer is not disclosed in the thread, but all three (VVDI-Prog, X-Prog, UPA-USB) are automotive-ECU tools that support HCS12 device unlock.

### 4.3 The specific objective stated by the researcher

> *"The next stage is to try and find a **C97292 Alu-TF** drive motor which has an **increased assist speed of 45km/h** over my motors 25km/h and see **how the speed assist is implemented in the MCU**."*
>
> *"I should also add that the Dflash and Pflash files from the MCU show clear signs of calibrations tables and maps within WinOLS."*

So the research plan is: **diff a 25 km/h image against a 45 km/h image** and locate the assist-speed constant/map. That is the correct and proven eBike/automotive methodology — and a volunteer has offered the donor: *"I have a US-model 2018 Specialized that probably has the C97292-100 motor… mine is definitely 45 km/hr. I've got access to a Segger J-Trace."*

https://mhhauto.com/printthread.php?tid=546419

### 4.4 The Specialized TCU firmware (separate target)

The TCU is a **different MCU** with a fully published exploit chain.

| Item | Detail |
|---|---|
| MCU | **STM32F105** (older STM32F1 revision) |
| Protection | **RDP** (readout protection), likely **Level 2** |
| Vulnerability | **FPB (Flash Patch and Breakpoint Unit) survives reboot** ⇒ stage1 executes after RDP unlocks |
| Chain | stage0 + stage1 uploaded to SRAM → BOOT pins to SRAM → power-cycle (unlocks flash read, SRAM survives) → stage0 configures FPB → BOOT pins to flash → **FPB boots stage1** → stage1 dumps flash over UART |
| Why two stages | You still cannot read flash *while booted from SRAM*; you need a reboot that lands on your patched vector |
| PoC | **CTXz/stm32f1-picopwner** |
| Hardware | **ST-Link** (SWD) + **Raspberry Pi Pico** (reset + UART) |
| Build note | Use the **USART3_TX** variant |

Source (full writeup): https://maxammann.org/posts/2026/08/specialized-tcu
PoC: https://github.com/CTXz/stm32f1-picopwner

Practical procedure outline:

```
1. Open TCU, locate SWD pads (SWDIO, SWCLK, NRST, GND). On SBC-D03 these are accessible.
2. Wire ST-Link V2 (genuine — clone firmware breaks on F1 timing).
3. Wire Pi Pico: one GPIO → NRST, one → BOOT0, UART RX ← USART3_TX.
4. Build picopwner with the USART3_TX firmware variant.
5. Run the harness: it SRAM-loads stage0/stage1, sets BOOT pins, power-cycles,
   flips BOOT pins back so FPB routes to stage1, captures the dump over UART.
6. Verify dump: check vector table at 0x08000000 and a plausible reset handler.
7. Analyse in Ghidra (ARM Cortex-M3, STM32F1 SVD available).
```

---

## 5. Hardware details (motor)

- **Single common motor-control PCB across the Brose range** (confirmed by clone experiment).
- Motor controller MCU: **MC9S12XEQ512** — HCS12X, 16-bit, 512 KB flash, XGATE coprocessor for real-time peripherals.
- Separate **PFlash** (code) and **DFlash** (calibration/EEPROM) regions.
- **Drive S Mag** variant uses magnetic gearing (hence quieter, different mechanical stack) — electronics unchanged.
- Sensors on the motor side: torque + cadence (as with Bosch), plus speed-sensor input from the frame.

Sources: https://mhhauto.com/printthread.php?tid=546419 · variant/mechanical notes: https://www.emtbforums.com/threads/spec-can-see-if-derestricted.28169/

---

## 6. MCU & chipset

```
┌───────────────────────── MOTOR CONTROLLER ─────────────────────────┐
│  MCU: Freescale/NXP MC9S12XEQ512   (HCS12X, 16-bit, 512 KB flash)   │
│   ├─ PFlash : program code (FOC, CAN stack, assist logic)          │
│   ├─ DFlash : calibration & tuning maps  ◀── WinOLS target          │
│   └─ XGATE  : coprocessor (peripheral/ISR offload)                  │
│                                                                     │
│  Gate driver → 3-phase inverter (6× MOSFET) → BLDC/PMSM             │
│  CAN transceiver → 250 kbps Extended CAN                            │
│  Security: HCS12X secured-flash register (defeated: VVDI/X-Prog)   │
└─────────────────────────────────────────────────────────────────────┘

┌───────────────────────── SPECIALIZED TCU ──────────────────────────┐
│  MCU: ST STM32F105   (Cortex-M3, STM32F1 family)                    │
│  Protection: RDP (likely Level 2)  ◀── bypassed via FPB/reboot      │
│  Ifaces: USB (diag), SWD (debug pads), CAN (250k ext), UART (dump) │
│  Extra: BLE on later variants (LevoEsp32Ble-class field defs)       │
└─────────────────────────────────────────────────────────────────────┘
```

- MCU identification: https://mhhauto.com/printthread.php?tid=546419
- TCU MCU + RDP: https://maxammann.org/posts/2026/08/specialized-tcu
- BLE field definitions for Levo (adjunct): https://github.com/Sepp62/LevoEsp32Ble · https://github.com/JamieMagee/specialized-turbo

---

## 7. Debug & extraction

### 7.1 Motor controller — the working path

```
Tool set for HCS12X motor controller
├── VVDI-Prog          (Xhorse automotive programmer, HCS12 support)
├── X-Prog            (abrites/other automotive MCU programmer)
├── UPA-USB v1.3+     (universal programmer, HCS12 secured-flash)
├── Rework: hot air station, IR preheater, flux, kapton
└── Analysis: WinOLS (maps), Ghidra (HCS12X S12X loader), IDA
```

Procedure as practised:

```
1. Extract motor controller PCB from the drive unit (Brose housing).
2. Identify MC9S12XEQ512 and its programming header / BDM pads.
   (HCS12 uses a BDM — Background Debug Module — interface;
    some programmers use BDM, others use vendor bootloader modes.)
3. Read the security state. If secured, apply the programmer's HCS12 unlock.
4. DUMP PFlash and DFlash SEPARATELY. Keep the pair.
5. Repeat the dump with a SECOND and THIRD programmer and diff them —
   the researcher did exactly this with VVDI / X-Prog / UPA-USB to
   "confirm the reads were good". Do the same. Silent bit errors in
   a secured-flash read are common and will brick a flash attempt.
6. Load DFlash into WinOLS, find map structures (axis pairs + 16-bit
   tables), correlate with the 45 km/h image when you get one.
7. Keep a known-good backup image before you EVER write anything.
```

> **Note the researcher's hardware:** this is *automotive ECU* tooling, not embedded-RE tooling. That is the single most useful insight in this whole repository: **Brose motor controllers are attacked with car-ECU tools, because the MCU is a car-class MCU.**

### 7.2 TCU — the working path

See §4.4. ST-Link + Pi Pico + PicoPwner. Full flash dump over UART.

### 7.3 What is still missing

- The **C97292 (45 km/h) image** — publicly requested, one volunteer offers a J-Trace.
- A published **map-by-map diff** of 25 vs 45 km/h assist curves.
- Confirmation whether **Specialized's customisation** (they layer their own software) changes the map addresses vs a generic Brose unit.

The thread's own status: *"This is obviously a work in progress and will complete a full report on all the findings in the near future."*
https://mhhauto.com/printthread.php?tid=546419

---

## 8. Speed limiter derestriction

### 8.1 Three routes, ranked by quality

```
┌──────────────────────────────────────────────────────────────────────┐
│ 1. FLASH THE 45 km/h IMAGE (best if you can get the donor)           │
│    Dump a C97292 Alu-TF / US 45 km/h motor → flash onto your unit     │
│    ✅ native behaviour, correct display, no spoof to detect          │
│    ⚠ requires identical hardware revision; keep backup; legal = your  │
│       jurisdiction's S-Pedelec rules                                 │
│    Status: demonstrated capability (cross-model clone already done),  │
│            specific 25→45 image swap still to be published           │
├──────────────────────────────────────────────────────────────────────┤
│ 2. MAP EDIT IN WinOLS (surgical, hardest to detect)                  │
│    Locate the assist-cutoff constant / speed-assist map in DFlash     │
│    ✅ native, no external hardware, display stays honest             │
│    ⚠ needs the 45 km/h image as a diff reference; checksum handling   │
├──────────────────────────────────────────────────────────────────────┤
│ 3. SPEED-SENSOR EMULATION (dongles — what the market sells)          │
│    Device between speed sensor and motor (or sensor+motor+TCU)       │
│    ✅ works today, reversible, no firmware risk                       │
│    ⚠ display under-reads, odometer wrong, cadence/speed map detection │
└──────────────────────────────────────────────────────────────────────┘
```

### 8.2 The commercial dongles (what they actually do)

All of these operate on **the speed signal**, not the firmware.

| Device | Class | Cables | Notes |
|---|---|---|---|
| **PLANET3** | Mechanical, 3:1 planetary | 0 (replaces magnet carrier) | Magnet rotates 3× slower ⇒ 25 → 75 km/h ceiling. **Undetectable electronically**; limited by cadence/speed map on Gen4 |
| **Levociraptor Gen2/Gen3** | Electronic, TCU-connected | plugs into TCU | BT app sets speed limit + wheel diameter; correct speed shown on MasterMind |
| **Levociraptor Gen4** | Electronic, TCU + **speed-sensor port** | 2 | For Brose **3.1** / Levo G4 / Vado 3; proprietary moulded Specialized connector; realtime activate/deactivate via walk button |
| **SpeedFun Furious Evo Easy** | Electronic | sensor | Levo/Kenevo/Tero/Como/Vado |
| **MBIQ-P** | Electronic, μC | sensor in-line | "speed manipulation (no halving)"; modes set by wheel movements; display wrong above ~22 km/h |
| **MTT SpecB** | **Sensor replacement** | swap sensor | Replaces the original speed sensor; **keep the original to revert**; 3 modes by wheel movement at power-on |

- Levociraptor Gen4 detail (realtime on/off, crash detection, MasterMind data, proprietary connector, firmware-update warning): https://site.levociraptor.com/gen-4
- Levociraptor installation across generations: https://www.crobikes.com/pages/levociraptor-installation
- MBIQ-P modes and behaviour: https://en.ebiketuningshop.com/products/mbiq-p-fuer-brose-specialized-levo-mbiq-p-tuning-modul-zum-entsperrren-von
- MTT SpecB (sensor swap, three modes): https://www.mountaintuning.com/pages/mtt-specb-tuning-sensor-for-specialized
- SpeedFun: https://www.speedfun.bike/en/prodotto/speedfun-furious-evo-easy-for-specialized-turbo-levo-kenevo-tero-como-and-vado/

### 8.3 PLANET3 — the mechanical case, and why Gen4 broke it

```
Single planet (3:1):
   Wheel 3 turns ──▶ magnet 1 turn ──▶ motor thinks 1/3 speed
   ⇒ limit × 3   (25 → 75 km/h EU;  20 → 60 mph US)

Dual planet (~1.5:1):
   ⇒ limit × 1.5 (25 → ~40 km/h EU; 20 → 30 mph US)

Levo Gen4 consequence:
   Specialized now samples ~25 s of continuous pedaling and checks the
   cadence-vs-speed "gear map". A 3:1 ratio implies an impossible gear in
   low gears ⇒ POWER CUT in gears 1–3 (largest cogs), no error shown,
   clears on restart. Dual planet ⇒ ~1.5× with gears 1–3 cut.
```

Direct quote from the tester: *"if you stop pedaling for just 1 second every 20 seconds, everything works."* And crucially: *"Nothing happens visibly – no error messages on the screen, none in the Specialized app."*

Source: https://www.planet3.bike/levo-gen4-derestriction-with-planet3/

### 8.4 Detection — what Specialized can and cannot see

| Claim | Verdict | Evidence |
|---|---|---|
| Speed-sensor chip inline: directly detectable | **No** | *"there is no way to directly detect either of these"* if removed; no logging of sensor tampering |
| Wheel-circumference change logged | **Yes on old Levo/Kenevo Gen1** (third-party app changes) | Newer Brose **does not allow that parameter change** |
| Inferring from **battery energy vs distance** | **Yes** — plausible inference | *"compare the battery life estimate with the number of miles recorded"* |
| Exact date a chip was plugged in | **Claimed by a dealer**, unverified | Levo Gen3 anecdote; treat as plausible-not-proven |
| Cadence/speed map check | **Yes on Gen4** | power cut, silent |

Sources: https://www.emtbforums.com/threads/spec-can-see-if-derestricted.28169/ · https://www.planet3.bike/levo-gen4-derestriction-with-planet3/

A field case that matters: a Levociraptor user with **wheel diameter set to 1000 mm** had a motor claim refused — Specialized *"still picked it up"* despite a TCU reset. So **do not assume a TCU reset erases everything**.
https://www.emtbforums.com/threads/levociraptor-turbo-levo-motor-failure-and-warranty-void.37093/

### 8.5 Why Brose tuning is easier than Bosch — and getting harder

Specialized/Brose **Gen2/Gen3** were the easiest full-fat platforms to derestrict: no secure boot chain to fight, no aggressive anti-tamper. The vendor-neutral summary:

> *"On Gen2/Gen3 they're all pretty much the same – if you can get access to CAN messages between the display/motor/speed sensor and simply modify the value of speed given to the motor to stay below the limit (~80% of the speed limit is what most chip makers use) then no manufacturer uses the rest of the available hardware to fight derestriction that actively."*
> — https://www.planet3.bike/levo-gen4-derestriction-with-planet3/

**Gen4 (2025+) changed that** with the cadence/speed map. That is the trend line: not better crypto, **better physics-based plausibility checking**.

---

## 9. Throttle & power tuning

- **No published throttle mod** for Brose mid-drives (same torque-sensor architecture as Bosch). Assist is torque-driven.
- **Power** is set by the motor's calibration maps (DFlash) — so the *legitimate high-value target on Brose is the flash image*, not a dongle. This is exactly what the MHH researcher is pursuing.
- **Levociraptor Gen4** adds an app-side feature set (crash detection, barometer/altimeter, thermometer, **BLEvo Smart Power**, realtime on/off) — that is TCU-side functionality, not motor power.
  https://site.levociraptor.com/gen-4
- **SL motors (1.1/1.2)** are a different platform with different tuning compatibility — do not assume Levociraptor Gen4 covers them (it explicitly does not).
  https://www.crobikes.com/products/levociraptor-gen-4

---

## 10. BMS & charger handshake elimination ★

### 10.1 Two gates, same as Bosch — but the charger gate is *documented*

```
┌─ GATE 1: BMS ↔ MOTOR (battery authenticity) ────────────────────────┐
│  CAN challenge-response on the 250k Extended bus.                    │
│  Non-genuine/non-authenticating pack ⇒ no motor output.              │
│  Not publicly reversed for Brose/Specialized specifically.          │
│                                                                      │
│  BUT: the practical escape hatch is BMS TRANSPLANT —                │
│  Specialized's OEM BMS on new cells keeps identity.                  │
└──────────────────────────────────────────────────────────────────────┘

┌─ GATE 2: CHARGER ↔ BMS (charge-port identity)  ★ SOLVED ───────────┐
│  Specialized/Brose charge ports use a ROSENBERGER connector whose     │
│  signal pin must be pulled to 5 V for the pack to accept charge.     │
│  Grin shipped a commercial adapter doing exactly this until Feb 2026.│
└──────────────────────────────────────────────────────────────────────┘
```

### 10.2 Gate 2 — the documented 5 V ID bypass (Brose/Specialized)

Verbatim from Grin Technologies' Cycle Satiator page:

> *"This **XLR to Rosenberger adapter** cable uses the straight version of the Rosenberger plug and has **one of the signal pins connected to a 5V supply**, making it compatible with **Specialized ebikes and other factory ebikes using the Brose based drive system**. The **right angle version of the Rosenberger plug does not fit** inside the charge port cavity of the Specialized battery enclosure."*

And the availability note: *"**February 2026 Update: We are no longer stocking this item because of the very low demand for it.**"*

https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html

**This is the single most useful, concretely documented charger-bypass fact in the entire eBike world**, and it applies to the Brose/Specialized ecosystem exactly as stated.

```
SPECIALIZED / BROSE CHARGE-PORT 5 V ID BYPASS

   Programmable charger (Grin Satiator 48V/8A, or bench PSU)
        │
        ├── V+ ─────────▶ Rosenberger pin (power)
        ├── GND ────────▶ Rosenberger pin (ground)
        └── 5 V ────────▶ Rosenberger SIGNAL pin   ◀── THE GATE
                                │
                         BMS accepts charger identity
                                │
                         charge port enabled → CC/CV proceeds
                         (BMS retains balancing + OVP + thermal)

   ⚠ Use the STRAIGHT Rosenberger plug.
   ⚠ Right-angle version does NOT fit the Specialized charge-port cavity.
   ⚠ Adapter discontinued Feb 2026 — you will be making your own.
```

**Build your own adapter** (the realistic 2026 path):

```
Parts:
  - Rosenberger RoPD / straight power connector (match the bike's socket)
  - 5 V regulated source, current-limited (e.g. 78L05 + resistor, or a
    small isolated DC-DC tapped from the charger's aux rail)
  - XT60 / Anderson to your charger

Steps:
  1. Multimeter the bike charge port: identify V+, GND, signal.
     (Do NOT assume pin order — Specialized used more than one harness.)
  2. Confirm signal pin is the one that wakes the dock: assert 5 V
     through 1 kΩ and watch for the port to present pack voltage.
  3. Set charger CV to the pack's full-charge voltage (verify cell count;
     full-fat Levo packs are 10S ⇒ 42.0 V).
  4. Limit current to ~0.5C and charge.
  5. Monitor: the BMS still tapers and can terminate on imbalance.
```

- Grin Satiator (programmable profiles, 80% charge, 95% efficiency, sealed): https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html
- Satiator serial protocol / firmware for scripting charge profiles — see the same page's "Serial Command Firmware" section.

### 10.3 Gate 1 — BMS authentication, and how to eliminate it in practice

Brose/Specialized has **not** had its challenge-response algorithm published (unlike Bosch where at least the frame IDs and behaviour are public). So the practical strategy is **avoid the problem**:

#### Route A — BMS transplant (reliable, recommended)

```
┌──────────────┐   B+/B-, balance leads   ┌─────────────────────┐
│ NEW 21700 /  │─────────────────────────▶│ ORIGINAL Specialized│──CAN──▶ Motor
│ 18650 cells  │                          │ / Brose BMS board   │  accepts
│ same S/P cfg │                          │ (flash untouched)   │
└──────────────┘                          └─────────────────────┘

Rules:
 - Match series/parallel EXACTLY — the BMS's voltage window and balance
   logic are built for one topology.
 - Keep the thermistors and their placement.
 - Keep the BMS powered/backed-up during work where possible; if the BMS
   loses its stored pack identity/calibration it may refuse.
 - Do NOT replace the BMS with a generic board: the motor will not get a
   valid answer and assist will never release.
```

#### Route B — BMS emulation (research-grade)

The shape is the same as Bosch (`[[02-Analysis/Notes/Bosch]]` §10.3) but **harder**, because there is no public frame-ID map for the Brose auth exchange:

```
1. Capture. 250k Extended CAN, log a full boot:
     candump -tz can0 | tee boot_*.log
   Look for a repeated request/response pair that appears only when a
   genuine battery is present, and never when it is absent.
2. Identify the pair by A/B testing:
     - boot with genuine pack → capture set S1
     - boot with pack disconnected (motor powered from bench, CAN only)
       → capture set S2
     - auth frames ≈ S1 − S2 (plus their periodic repeats ~100–500 ms)
3. Check for check bytes / counters — the Levo protocol family uses them.
   Recompute per the documented scheme: levo-tcu-protocol/protocol/
4. Emulate with an STM32/ESP32 + MCP2515 or native CAN-FD-capable transceiver
   (250k classic is enough). Answer the periodic challenge, and ALSO
   emulate SoC / voltage / current telemetry — a valid auth with
   implausible current will be rejected on plausibility grounds.
5. Verify: no BMS fault on the TCU, assist releases, and it survives a
   power cycle (challenge changes on boot).
```

#### Route C — Digital ownership / lock states

On Specialized, a pack bound to another account or a locked mode can present as a comms/auth failure. Rule this out before assuming crypto.

### 10.4 Third-party battery support — verdict

| Goal | Verdict | Route |
|---|---|---|
| Re-cell a Levo/Kenevo pack | ✅ Works | **Keep OEM BMS**, match topology exactly |
| Custom pack on Specialized bike | ⚠ Hard | OEM BMS + matching harness; authentication not publicly solved |
| Generic 36 V pack, plug & play | ❌ Refused | No valid challenge answer |
| Higher-capacity pack, same BMS | ✅ Usually | BMS reads SoC; capacity increase is transparent if topology matches |
| Pack from another bike | ⚠ Trial | Same-generation OEM packs generally aut **if** not account-locked |

### 10.5 Third-party charger support — verdict

| Goal | Verdict | Route |
|---|---|---|
| Charge Specialized/Brose pack off-bike | ✅ **Works with 5 V ID** | Straight Rosenberger + 5 V on signal pin (§10.2) |
| Grin Cycle Satiator on Levo | ⚠ Adapter needed | Adapter **discontinued Feb 2026**; build your own |
| Generic charger, no ID line | ❌ No charge | Port stays gated |
| Partial (80%) charge for longevity | ✅ With a programmable charger | Satiator profiles / bench PSU |
| 6A vs 4A OEM chargers | BMS-managed | Pack manages taper — bigger charger ≠ proportionally faster |

**Cross-check with Bosch:** the *same* 5 V-signal-pin principle is what the Grin adapter description implies for "other factory ebikes" — but on Bosch the charge dock is explicitly **BMS-gated at 0 V until handshake** (OpenBattery), so Bosch needs the equivalent assertion on its own ID pin. See `[[02-Analysis/Notes/Bosch]]` §10.4.

---

## 11. Third-party battery support (expanded notes)

- **Specialized 1.x / 2.x packs** are physically Brose-family. A Brose-generic pack with a **Specialized BMS** is the only sane third-party-ish route.
- **Cell format**: full-fat Levo packs are commonly **10S** (36 V nominal, 42.0 V full). Verify before choosing a charger CV.
- **Capacity upgrades** work because the BMS measures SoC from cell voltage + coulomb counting; a larger pack just reads as "full longer".
- **Warranty/telemetry**: Specialized has demonstrated the ability to identify tuning from stored ride data (`spec-can-see-if-derestricted` thread) — **assume ride data is stored and uploaded**.

---

## 12. Third-party charger support (expanded notes)

- The **Rosenberger** connector family is the physical standard for Levo charge ports. Straight vs right-angle geometry is a hard constraint inside the battery enclosure cavity.
- **Grin Satiator** capabilities relevant here: 48 V/8 A (24–52 V packs) or 72 V/5 A (up to 84 V), sealed, fanless, 0.99 PF, programmable profiles, field-upgradable firmware, serial command interface for automation.
  https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html
- **Charge-termination behaviour**: BMS may trip on cell imbalance at the end of charge; a programmable charger shows this as a distinct fault state.
- If you are scripting charge profiles, the Satiator's **serial command firmware** section on that page is the interface reference.

---

## 13. Full install & use manual

### 13.1 Dumping the Brose motor controller (bench procedure)

```
PREREQ  Motor removed from bike, housing opened on a clean bench, ESD strap.
TOOLS   VVDI-Prog, X-Prog, UPA-USB (any two minimum, three to cross-verify),
        hot-air station, IR preheater, flux, kapton, fine probes,
        bench PSU 12 V, WinOLS, Ghidra, IDA.

 1. Identify the MC9S12XEQ512 and its BDM/programming pads.
 2. Photograph the board and note the motor's Brose code (C97272-100 etc.).
 3. Read the HCS12X security state with programmer #1.
 4. If secured: apply the programmer's HCS12 secured-flash unlock.
 5. Dump PFlash and DFlash SEPARATELY. Save as motor_<code>_pflash.bin /
    motor_<code>_dflash.bin.
 6. Repeat with programmer #2. diff the dumps. Any mismatch → re-read.
 7. Repeat with programmer #3. Three-way agree = trusted image.
 8. Archive the verified image with a SHA256 and the motor code.
 9. Open DFlash in WinOLS: find axis-pair + 16-bit table structures.
10. When you obtain a 45 km/h (C97292) image, diff the two DFlash files
    to locate the assist-cutoff constant and its surrounding map.
11. Only then consider writing — and only with a verified backup and the
    correct checksum routine.
```

### 13.2 Dumping the Specialized TCU (STM32F105)

```
 1. Open TCU (SBC-D03 on 2021 Levo). Locate SWD pads.
 2. ST-Link V2 (genuine) → SWDIO / SWCLK / GND / (NRST optional).
 3. Pi Pico → NRST (reset control), BOOT0 (boot-mode control),
               UART RX ← USART3_TX.
 4. Build CTXz/stm32f1-picopwner with the USART3_TX firmware variant.
 5. Run harness: SRAM-load stage0/stage1 → BOOT pins to SRAM → power-cycle
    (unlocks flash read; SRAM survives) → stage0 sets FPB → BOOT pins to
    flash → FPB routes to stage1 → stage1 dumps over UART.
 6. Validate: 0x08000000 contains a plausible vector table.
 7. Load into Ghidra with the STM32F1 SVD.
```

Source: https://maxammann.org/posts/2026/08/specialized-tcu · https://github.com/CTXz/stm32f1-picopwner

### 13.3 Installing a Levociraptor Gen4 (Brose 3.1 / Levo G4)

```
 1. Verify motor = Specialized/Brose 3.1 and TCU = MasterMind T3.
    (Gen4 kit does NOT work on 2.1, 2.2, SL 1.1, SL 1.2.)
 2. Remove the battery (needed to route the speed-sensor cable).
 3. Route the speed-sensor cable through the frame to the motor.
 4. Connect the Gen4 proprietary moulded connector + speed-sensor cable.
 5. Refit battery; power up; confirm normal boot, no error codes.
 6. Pair the free Levociraptor app over BLE: set speed limit + wheel
    diameter; check for kit firmware updates.
 7. Activate/deactivate: walk button <1 s, or app, or remote.
 8. IMPORTANT: do NOT update the BIKE's motor firmware expecting it to
    help — vendor states bike firmware updates can block/disable tuning.
```

Source: https://www.crobikes.com/pages/levociraptor-installation · https://site.levociraptor.com/gen-4

### 13.4 Replacing the speed sensor with an MTT SpecB

```
 1. Keep the ORIGINAL sensor — reverting = refit it.
 2. Unplug the OEM sensor, fit the SpecB.
 3. Choose mode at power-on by moving the magnet past the sensor:
      Mode 1 (default): tuning always on, highest supported speed
      Mode 2: tuning always off, 25 km/h, correct display
      Mode 3: tuning on only if magnet held in front of the sensor ≥4 s
              while the bike boots
 4. Walk-assist continues to work; no extra battery required.
```

Source: https://www.mountaintuning.com/pages/mtt-specb-tuning-sensor-for-specialized

### 13.5 Charging a Levo pack with a third-party programmable charger

```
 1. Identify pack topology (commonly 10S ⇒ 42.0 V CV). VERIFY.
 2. Build/obtain a STRAIGHT Rosenberger adapter with 5 V on the signal pin.
 3. Configure charger profile: CV = 42.0 V, I ≤ 0.5C, or an 80% profile.
 4. Connect; confirm the port presents voltage (BMS accepted identity).
 5. Charge; watch for early termination (cell imbalance) — that's the BMS
    doing its job, not a bypass failure.
```

---

## 14. Tools & software

| Tool | Class | Use | Link |
|---|---|---|---|
| **VVDI-Prog** | Automotive MCU programmer | HCS12X unlock + dump | (Xhorse; vendor-distributed) |
| **X-Prog** | Automotive MCU programmer | Independent dump for cross-verify | (vendor-distributed) |
| **UPA-USB** | Universal programmer | Third independent read | (vendor-distributed) |
| **WinOLS** | ECU map editor | Locate tuning maps in DFlash | (EVC/winols-distributed) |
| **Ghidra** | Disassembler | HCS12X + STM32F1 analysis | https://ghidra-sre.org |
| **ST-Link V2** (genuine) | Debug probe | TCU SWD | — |
| **Raspberry Pi Pico** | Harness | Reset/BOOT/UART for PicoPwner | — |
| **CTXz/stm32f1-picopwner** | PoC | STM32F1 RDP bypass | https://github.com/CTXz/stm32f1-picopwner |
| **Segger J-Trace** | Debug probe | Alternative HCS12X/flash path | — |
| **CANable / PCAN / python-can / SavvyCAN** | CAN stack | 250k Extended capture | — |
| **setha-maker/levo-tcu-protocol** | Open protocol code | C/Python encoder, DBC, check bytes, pinouts | https://github.com/setha-maker/levo-tcu-protocol |
| **belese/brose_info** | Open research | CAN/LIN/BT + HMI bootloader/firmware hex | https://github.com/belese/brose_info |
| **ReadieFur/OpenTCU** | Open research | Bus decoding research | https://github.com/ReadieFur/OpenTCU/tree/research |
| **Sepp62/LevoEsp32Ble** | Open | BLE field definitions | https://github.com/Sepp62/LevoEsp32Ble |
| **JamieMagee/specialized-turbo** | Open | First BLE experiments | https://github.com/JamieMagee/specialized-turbo |
| **Grin Cycle Satiator** | Programmable charger | 5 V-ID charge of Specialized/Brose packs (adapter discontinued) | https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html |
| **Levociraptor Gen2/3/4** | Tuning kit | Speed limit via TCU (+ sensor on Gen4) | https://site.levociraptor.com/gen-4 |
| **PLANET3** | Mechanical | 3:1 or 1.5:1 magnet reduction | https://www.planet3.bike/how-to-derestrict-an-electric-bike/ |
| **MBIQ-P / MTT SpecB** | Tuning kit | Inline / sensor-swap emulation | https://en.ebiketuningshop.com/products/mbiq-p-fuer-brose-specialized-levo-mbiq-p-tuning-modul-zum-entsperrren-von |

---

## 15. ASCII diagrams

### 15.1 Full attack tree

```
                        BROSE / SPECIALIZED
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
   ┌────▼─────┐         ┌──────▼──────┐        ┌──────▼──────┐
   │  MOTOR   │         │    TCU      │        │    BMS      │
   │ MC9S12X  │         │ STM32F105   │        │ + charger   │
   └────┬─────┘         └──────┬──────┘        └──────┬──────┘
        │                      │                      │
   ┌────▼──────┐         ┌─────▼─────┐        ┌───────▼───────┐
   │ VVDI/XProg│         │ ST-Link + │        │ 5 V ID pin    │
   │ UPA-USB   │         │ Pi Pico   │        │ (SOLVED)      │
   │ unlock →  │         │ PicoPwner │        │               │
   │ dump      │         │ → flash   │        └───────┬───────┘
   │ P+D flash │         │ dump      │                │
   └────┬──────┘         └─────┬─────┘          ┌─────▼──────┐
        │                      │                │ Charge ok  │
   ┌────▼───────────┐    ┌─────▼────────┐       └────────────┘
   │ WinOLS maps    │    │ Ghidra       │
   │ diff 25 vs 45  │    │ protocol RE  │      ┌────────────┐
   │ km/h images    │    └──────────────┘      │ BMS AUTH   │
   └────────────────┘                          │ (UNSOLVED) │
                                               │ → transplant│
                                               │   OEM BMS   │
                                               └────────────┘
```

### 15.2 Speed-sensor emulation paths

```
 (a) INLINE (1–2 cables)
   [sensor]──pulse──[DONGLE]──clamped pulse──▶[Motor]
                    clamp at ~22 km/h       (display lies)

 (b) TCU-CONNECTED (Levociraptor Gen2/3)
   [sensor]──────────────▶[Motor]
        [TCU]◀─[Dongle]─▶ sets limit + wheel dia; display honest

 (c) TCU + SENSOR (Levociraptor Gen4, Brose 3.1)
   [sensor]──▶[Dongle]──▶[Motor]
        [TCU]◀──┘  correct speed/distance on MasterMind

 (d) MECHANICAL (PLANET3)
   wheel 3× ──▶ magnet 1×  (no electronics, no CAN)

 (e) SENSOR SWAP (MTT SpecB)
   [SpecB sensor]──▶[Motor]   keep OEM sensor to revert
```

### 15.3 Power/wake on the bench (from the Levo TCU reverse engineering)

```
   Pack 36 V ──────────────▶ Motor
   Switched 12 V ──▶ buck ──▶ TCU/ESP32
   Wake line (~pack V) ──[button]──[10 kΩ]──▶ wake input
   CAN H/L ── 250k Extended ── TCU / Motor / Battery
```

---

## 16. References

1. MHH Auto — Brose E-bike Motor CAN hacking and Firmware (MC9S12XEQ512, VVDI/X-Prog/UPA-USB, 250k Extended CAN, DBC, cross-model clone, WinOLS maps) — https://mhhauto.com/printthread.php?tid=546419
2. Max Ammann — Reverse engineering the Specialized TCU (STM32F105, RDP, FPB/reboot exploit) — https://maxammann.org/posts/2026/08/specialized-tcu
3. CTXz/stm32f1-picopwner — the exploit PoC — https://github.com/CTXz/stm32f1-picopwner
4. setha-maker/levo-tcu-protocol — README (SBC-D03, protocol scope, wake/power) — https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/README.md
5. setha-maker/levo-tcu-protocol — CAN protocol doc (messages, timing, check bytes, telemetry) — https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/docs/can-protocol.md
6. setha-maker/levo-tcu-protocol — pinouts (bike, handlebar remote, battery CAN contacts) — https://raw.githubusercontent.com/setha-maker/levo-tcu-protocol/HEAD/hardware/pinouts.md
7. ReadieFur/OpenTCU — BusDecoding research — https://raw.githubusercontent.com/ReadieFur/OpenTCU/research/Documentation/BusDecoding.md
8. belese/brose_info — CAN/LIN/BT info + HMI bootloader/firmware hex — https://github.com/belese/brose_info
9. Grin Technologies — Cycle Satiator (Rosenberger adapter, 5 V on signal pin, straight vs right-angle, Feb 2026 discontinuation) — https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html
10. PLANET3 — How to derestrict an electric bike (mechanical 3:1, electronic taxonomy, wheel-circumference math) — https://www.planet3.bike/how-to-derestrict-an-electric-bike/
11. PLANET3 — PLANET3 derestriction explained (3:1 magnet reduction) — https://www.planet3.bike/planet3-derestriction-explained/
12. PLANET3 — Levo Gen4 derestriction (cadence/speed map, 25 s sampling, gears 1–3 power cut, Gen2/Gen3 honesty) — https://www.planet3.bike/levo-gen4-derestriction-with-planet3/
13. EMTB Forums — Spec can see if derestricted? (no direct sensor detection; battery-energy-vs-distance inference; Gen1 wheel-circumference logging) — https://www.emtbforums.com/threads/spec-can-see-if-derestricted.28169/
14. EMTB Forums — Levociraptor, motor failure and warranty void (1000 mm wheel diameter, TCU reset insufficient) — https://www.emtbforums.com/threads/levociraptor-turbo-levo-motor-failure-and-warranty-void.37093/
15. Levociraptor — Gen 4 official page (Brose 3.1, MasterMind T3, realtime on/off, proprietary connector) — https://site.levociraptor.com/gen-4
16. CRO Bikes — Levociraptor installation Gen2/3/4 (motor firmware warning) — https://www.crobikes.com/pages/levociraptor-installation
17. CRO Bikes — Levociraptor Gen 4 product (compatibility: not 2.1/2.2/SL 1.1/SL 1.2) — https://www.crobikes.com/products/levociraptor-gen-4
18. E-Bike Tuning Shop — MBIQ-P for Brose/Specialized (speed manipulation, no halving, 3 modes, display wrong >22 km/h) — https://en.ebiketuningshop.com/products/mbiq-p-fuer-brose-specialized-levo-mbiq-p-tuning-modul-zum-entsperrren-von
19. Mountain Tuning — MTT SpecB (sensor replacement, 3 modes by wheel movement, keep original sensor) — https://www.mountaintuning.com/pages/mtt-specb-tuning-sensor-for-specialized
20. SpeedFun — Furious Evo Easy for Levo/Kenevo/Tero/Como/Vado — https://www.speedfun.bike/en/prodotto/speedfun-furious-evo-easy-for-specialized-turbo-levo-kenevo-tero-como-and-vado/
21. Sepp62/LevoEsp32Ble — BLE field definitions — https://github.com/Sepp62/LevoEsp32Ble
22. JamieMagee/specialized-turbo — first BLE experiments — https://github.com/JamieMagee/specialized-turbo
23. Bosch companion — `[[02-Analysis/Notes/Bosch]]` §10.3/§10.4 (challenge-response, 591/530, BMS-gated dock) — https://open-battery.org/docs/bosch/smart-system/authentication/
