# Bosch eBike Drive System — Firmware & Hardware Hacking Reference

> Authorized security research · Obsidian vault: `01-Research/eBike-Firmware/02-Analysis/Notes/`
> Companion document: [[02-Analysis/Notes/Brose]]
> Scope: Bosch eBike System 2 (BES2, Gen 2/3/4) and the smart system (BES3, Gen 4-Smart/Gen 5), with emphasis on the **BMS/charger authentication handshake** and how to defeat it.
> **⭐ TL;DR (plain English):** Bosch e-bike motors are the hardest mainstream brand to hack at the "brain" level (the motor's internal firmware, which nobody has publicly copied out — it's locked down with secure boot and dealer-signed updates). The real weak point is the electronic "password handshake" that the motor, battery, and charger use to recognise each other over a shared wire network called a CAN bus (a two-wire industrial network Bosch calls the "eBike Bus"). A third-party charger can be made to work by faking the charger side of that handshake (a documented 5-volt signal-line trick), because the charger dock stays at 0 V until the battery approves it. A third-party battery on a Bosch bike, however, cannot realistically be used, because the battery-to-motor challenge-response (a question-and-answer check meant to prove the battery is genuine) has been captured on the wire but no working solver has been published. The speed-limit "unlock" most people buy is not a hack at all — it's the official region setting changed with a dealer tool.

---

## 0. Executive summary

Bosch is the hardest mainstream eBike platform to attack at the firmware layer, and for a specific reason: **the security boundary is not the MCU, it's the CAN authentication**. There is no publicly known flash dump of a Bosch Drive Unit. What *is* well documented is the byte-level authentication dance between battery, motor and charger — the challenge-response on the Bosch eBike Bus — and that is the choke point that decides whether a third-party pack, a repaired BMS, or a non-Bosch charger works at all.

Three layers must be understood separately:

| Layer | What it protects | Attack status |
|---|---|---|
| Firmware/bootloader (BDU) | Drive unit code, torque maps, speed-limit constant | No public dump; secure boot + dealer-signed updates |
| CAN authentication (BMS ↔ drive unit) | Genuine battery, SoC/current data integrity | **Frames captured (0x72/0x73 → 0x80/0x81); answer generation unsolved publicly** |
| Charger handshake (charger ↔ BMS) | Charger identity, charge current negotiation | **Bypassable — dock is BMS-gated, reads 0 V until handshake; 5 V sense line tricks documented** |

The practical conclusion up front: **you do not need to crack Bosch crypto to run a third-party charger** (that fight is won by emulating the charger-side handshake), **but you cannot practically run a third-party battery on a Bosch bike** without solving the BMS challenge-response, which nobody has published a working solver for. The speed-limit "unlock" that actually works at scale is not a hack at all — it is the official region-profile change through the dealer tool.

---

## 1. Overview & ecosystem

### 1.1 Generations and product lines

Bosch's own generation naming is inconsistent; the reliable identifier is the **BDU code**.

| Era | System | Drive units (BDU) | Notes |
|---|---|---|---|
| 2011–2013 | Gen 1 | early mid-drives | Incompatible with everything later |
| 2013–2019 | Gen 2 (BES2) | Active Line, Active Line Plus, Performance Line, Performance Line CX, Cargo Line | Longest production run; visually distinct by small chainring |
| 2019–2020 | Gen 3 (BES2) | Active Line derivatives | Often "Gen 3" nomenclature for Active Line |
| 2020–2024 | Gen 4 (BES2) | **BDU450CX** (CX), BDU37x family | 85 Nm / 600 W / 340% support; 2.9 kg magnesium housing |
| 2022+ | smart system (BES3) | **BDU374Y** (CX Gen4 Smart), BDU378Y (Perf Speed), BDU336Y (Performance Line) | Same motor core, new comms/ecosystem |
| 2024+ | smart system (BES3) Gen 5 | **BDU384Y** (CX, 100→120 Nm), BDU386Y (CX-R), BDU388Y (Performance Line Speed), BDU347Y (PX) | Replaced Gen 4 Sept 2024 |
| 2024+ | smart system | **BDU314Y / BDU3142–BDU3145** (SX), BDU314Y family | Lightweight 60 Nm |

Key fact for firmware work: **BDU450CX vs BDU374Y share the same physical drive-unit design but differ in system electronics.** The smart-system variant speaks the newer eBike Bus and supports OTA via the eBike Flow app; the BES2 variant has dealer-loaded firmware only.

- Bosch BDU table and generation breakdown: https://bicifix.net/bosch-e-bike-motors-guide
- Bosch Gen4 CX product/BDU page: https://www.bosch-ebike.com/en/products/performance-line-cx
- Gen4 vs Gen5 comparison incl. BDU codes: https://www.linexo.de/magazin/teile-komponenten/bosch-cx-der-neue-bosch-performance-line-antrieb-gen5
- Gen4 internal architecture write-up (torque + cadence sensor, magnesium housing): https://www.emtbforums.com/bike-finder/motors/2

### 1.2 Displays / head units

The display is not decorative — on BES2 it is often the **USB-C diagnostic entry point** into the whole bus.

| Display | System | Diagnostic access |
|---|---|---|
| Intuvia | BES2 | Micro-USB; EBT Unlock Key uses this port |
| Purion | BES2 | Micro-USB (via dealer cable on some revisions); also a CAN node |
| Nyon (1st gen) | BES2 | Micro-USB |
| Kiox (BES2) | BES2 | Micro-USB |
| Kiox 300/500 | BES3 | USB-C, DiagnosticTool 3 entry |
| LED Remote | BES3 | USB-C (EB1212002H cable) — primary dealer diag port |
| System Controller / Mini Remote | BES3 | Bus node only |

- USB/display diagnostics and BES3 topology: https://open-battery.org/docs/bosch/smart-system/service-tools/
- Display-as-CAN-node evidence (Purion talks to motor + battery over CAN): https://community.home-assistant.io/t/bosch-ebike-flow-app-integration-bes3/586068?page=2

---

## 2. Module communication topology

Bosch's internal bus is marketed as the **"eBike Bus"** — physically a **CAN bus** (Bosch automotive CAN heritage), logically Bosch-proprietary. Every module on a Bosch bike is a CAN node.

```
                       ┌──────────────────────────────────────┐
                       │   Bosch eBike Bus  (CAN, 2-wire H/L) │
                       │   120 Ω termination both ends        │
                       └───┬────────┬──────────┬──────────┬───┘
                           │        │          │          │
                 ┌─────────▼──┐ ┌───▼─────┐ ┌──▼───────┐ ┌▼─────────┐
                 │ Drive Unit │ │Battery  │ │ Display  │ │ ABS /    │
                 │ (BDU45x /  │ │PowerTube│ │Kiox/LED  │ │ eShift / │
                 │  BDU37x)   │ │/Power-  │ │Remote/   │ │ Connect  │
                 │ IMU+torque │ │ Pack    │ │Purion    │ │ Module   │
                 │ +cadence   │ │ +BMS    │ │(USB diag)│ │ (BLE/4G) │
                 │ +speed in  │ │ +cell   │ │          │ │          │
                 │            │ │ AFE     │ │          │ │          │
                 └─────┬──────┘ └────┬────┘ └──────────┘ └──────────┘
                       │             │
                 ┌─────▼──────┐  ┌───▼──────────┐
                 │ Speed      │  │ Charge port  │
                 │ sensor     │  │ (BMS-GATED — │
                 │ (spoke or  │  │ 0 V until    │
                 │  rim mag)  │  │ handshake)   │
                 └────────────┘  └───┬──────────┘
                                      │
                              ┌───────▼────────┐
                              │ Bosch charger  │
                              │ (smart 2A/4A/  │
                              │  6A or Std)    │
                              └────────────────┘
```

Nodes and their roles (BES3, per OpenBattery component enumeration): drive unit, **both battery slots**, remote control, head unit, connect module, ABS. A read-only open tool enumerates exactly these: https://github.com/rweijnen/bosch-bes3-reader

**Termination and wiring:** standard CAN physical layer, 120 Ω at each end, differential pair. On the battery connector there are additionally **power (36 V)** and a **5 V sense/handshake rail** that the BMS uses to gate the charge port — see §10.

---

## 3. Bus protocols

### 3.1 The eBike Bus (proprietary profile over CAN)

Bosch does not publish a protocol document. What is known from captures:

- Standard 11-bit arbitration IDs. The handshake uses **0x72/0x73** (bike → battery, the *challenge*) and **0x80/0x81** (battery → bike, the *answer*). This is **authentication, not encryption** — status/telemetry frames flow plaintext; only the answer is gated.
- There is a **second, independent auth door**: the BES2 BMS also speaks **UDS over CAN** (dealer-tool path) with SecurityAccess `0x27` — `27 11` returns a 16-byte seed, `27 12` key is **uncracked**. Fault codes (0x19) read free after `10 03`; charge-cycles/Ah/min-max-temp are locked (`NRC 0x33`). See [[02-Analysis/Notes/Bosch CAN Bitrate UDS]].
- The challenge and answer are each **two CAN frames**; content of 0x72 predicts 0x73, and 0x80 predicts 0x81.
- The drive unit **re-confirms authentication roughly every 250 ms**. Miss it and it cuts assist.
- Non-authenticating pack ⇒ **fault 591 "Authentication error"**; Bosch remedy verbatim: *"Switch off the eBike, remove the eBike battery and reinsert the eBike battery. Restart the system."*

Sources: https://github.com/gregyedlik/handshake and https://open-battery.org/docs/bosch/smart-system/authentication/

### 3.2 Diagnostic interface

- **BES2 / classic:** USB via display (micro-USB) or the **TL9400 USB diagnostic dongle** into the dealer PC application.
- **BES3:** USB-C (`EB1212002H`, BOH695444, 2 m cable) from laptop to **LED Remote** or Kiox; the *Bosch DiagnosticTool 3* software then talks to every node via the drive unit's system controller.
- The tool transmits **torque, temperature, current, voltages and battery serial numbers to Bosch** (per Bosch privacy page).

Sources: https://open-battery.org/docs/bosch/smart-system/service-tools/ · cable part: https://www.bike24.com/p2855593.html

### 3.3 Reverse-engineered frame catalogue (what to look for)

| ID | Direction | Meaning (as understood) |
|---|---|---|
| `0x72` / `0x73` | bike → battery | Challenge half 1 / half 2 |
| `0x80` / `0x81` | battery → bike | Response half 1 / half 2 |
| REGIO_SPEED_CONFIGURATION | bike ↔ drive unit | Region + speed class ("Europe, 45 km/h (S-Pedelec class)") |
| Battery status block | battery → bike | SoC, voltage, current, temp, cycle count |

The `REGIO_SPEED_CONFIGURATION` field is decoded by name in a public read-only BES3 tool:
https://github.com/rweijnen/bosch-bes3-reader (`src/messageTypes.js`)

### 3.4 How to actually tap it

```
Hardware:  MCP2515 + CAN transceiver breakout  ←→  Arduino Uno   (used in P6g9YHK6 repo)
       or:  CANable 2.0 (SLCAN) / PEAK PCAN-USB / Kvaser U100 on Linux
       or:  Saleae/canable with python-can + cantools
Software:  python-can, candump/cansniffer (socketcan), SavvyCAN, Wireshark CAN dissectors
           logic analyzer (Saleae Logic 8 / DSLogic) on H/L + a trigger on SOF
```

Concrete capture stack used by the Bosch battery research repo (MCP2515 + Arduino Uno):
https://github.com/P6g9YHK6/Bosch-Battery-Can-Bus

Linux socketcan quickstart:

```bash
sudo ip link set can0 up type can bitrate 500000      # BES2 PowerPack/BDU365 = 500 kbit/s; Classic Line Gen1 = 125 kbit/s; BES3 = CAN FD 500k+2M
candump -tz can0 | tee bosch_bus.log
# filter just the auth dance:
candump can0,072:7FF,073:7FF,080:7FF,081:7FF
```

Recording automation reference implementation (Python, logs full handshakes):
https://github.com/gregyedlik/handshake/blob/master/main.py

---

## 4. Firmware details

### 4.1 What is known

- **No public flash dump of a Bosch Drive Unit exists.** Endless Sphere's long-running Gen4 modding thread concludes "Bosch is un-hackable" at that layer: https://endless-sphere.com/sphere/threads/bosch-performance-line-cx-gen-4-modding.120142
- Firmware is **locked-bootloader / secure-boot**, delivered as **dealer-signed packages** via the Partner Portal, and pushed by DiagnosticTool 3 or, on BES3, OTA by the eBike Flow app.
- The **speed limit is compiled into drive-unit firmware** and is *not* an exposed parameter in DiagnosticTool 3 — the tool explicitly cannot change it (OpenBattery service-tools page). The *region* profile, however, is a dealer-writable configuration that selects which compiled-in limit applies (see §8).
- Bosch's tool-side telemetry upload (torque, temperature, current, voltages, battery serials) means **anything you do through the dealer tool is logged on Bosch's servers**.

### 4.2 Update distribution path

```
Bosch Partner Portal (b2b.bosch-ebike.com)
        │  dealer credentials required
        ▼
DiagnosticTool 3 on Windows laptop
        │  signed .bpc brand-profile / firmware package
        ▼
USB-C → LED Remote / Kiox 300  ──CAN──▶  Drive Unit / Battery BMS
        │
        ▼
Bosch backend: telemetry + service case attached to eBike system ID
```

- Partner portal / tool access: https://b2b.bosch-ebike.com/us/en
- Bosch software-update index: https://www.bosch-ebike.com/us/service/software-updates
- Tool + CapacityTester as dealer service products: https://help.bosch-ebike.com/us/help-center/asset-asf-00339

### 4.3 BES2 vs BES3 firmware handling — a critical distinction for repairs

- **BES2 PowerPack** (BBS/BBR 245/265/275): BMS does **not** self-brick when cells are disconnected — the whole independent re-cell market exists because of this.
- **PowerTube / smart-system packs**: "suicide BMS" behaviour is real — disconnecting cells can brick the BMS.
- A re-cell that **keeps the original BMS** keeps pack identity and re-authenticates with no dealer step. Replacing the BMS with a non-Bosch board turns the pack into a generic 36 V battery that a BES2 bike **refuses**.

Source: https://open-battery.org/docs/bosch/powerpack-bes2/

---

## 5. Hardware details (drive unit)

Public teardown data is thin; Bosch publishes no BOM. What is confirmed by physical teardown videos and sensor descriptions:

- **Magnesium die-cast housing**, Gen 4 ~2.9 kg, ~50% smaller volume than Gen 3, 25% narrower silhouette.
- Internal sensors: **torque sensor** (strain-gauge style on the crank spindle) and **cadence sensor** (crank rotation), plus motor-side rotor position sensing for FOC.
- **Freewheel/clutch** between motor and cranks (the well-known "clack" on descents).
- A single **motor-control + system-controller PCB** stack; the system controller is the node that terminates CAN and hosts the speed/region configuration.
- **Water ingress** is the dominant failure mode (bearing on the non-drive side), not electronics.

- Gen4 disassembly (video, physical layout): https://www.youtube.com/watch?v=Ho2mshbBfAA
- Gen4 internals and sensor close-ups (torque sensor, cadence sensor, housing without cover): https://www.bosch-ebike.com/en/products/performance-line-cx
- Water-damage failure pattern in the field: https://www.emtbforums.com/bike-finder/motors/2

---

## 6. MCU & chipset

Bosch does not disclose the drive-unit MCU. Reasoned inference from teardowns of the era and from adjacent Bosch products:

- **Motor control:** a Cortex-M class MCU (STM32-class or Bosch's own/ASIC-assisted motor controller) running FOC, with the torque/cadence loop local to the board.
- **System controller / comms:** separate MCU terminating the eBike Bus and the USB diagnostic path; this is the attackable surface (it exposes the CAN stack and the region configuration).
- **BMS MCU:** a dedicated BMS controller with an AFE (analog front end) for cell monitoring, balancing and MOSFET protection, plus the CAN authentication stack. Bosch names **no** BMS IC vendor, MOSFET count, thermistor count or fuse rating publicly.

OpenBattery is explicit about this blind spot: *"Bosch describes the BMS, fuse, isolation, venting, and sealing only at a high level, and names no BMS IC vendors…"* — https://open-battery.org/docs/bosch/smart-system/architecture

> **Do not over-read this section.** Unlike the Specialized/Brose TCU (a confirmed **STM32F105** with a published RDP bypass, see [[02-Analysis/Notes/Brose]]), no Bosch **drive unit** MCU part number has been published. The **display head unit (Kiox)** MCU *is* documented from a teardown: **STM32F469IIH6** (+ W25M512JV flash, W9864G6KH SDRAM) — see [[02-Analysis/Notes/Bosch BES3 Transport Surface]]. Any claim of a specific Bosch *drive unit* MCU is speculation until someone produces a die photo or a UART/JTAG dump.

---

## 7. Debug & extraction

### 7.1 Dealer access

- **DiagnosticTool 3** (BES3) / PC diagnostic software 4.3.x (BES2) — requires verified Partner Portal credentials.
- Functions: firmware update, error-log read, charge-cycle read, capacity/SoH measurement (via CapacityTester), targeted discharge, component-approval checks (e.g. PowerMore 250 retrofit).
- **The speed limit is not modifiable in the tool** — only the *region profile* it applies.

### 7.2 What an independent can and cannot do (without credentials)

| Possible without dealer creds | Requires DiagnosticTool 3 |
|---|---|
| Plug-and-play battery replacement (genuine, same gen) | DualBattery enablement |
| Read live data if you own the hardware | Drive-unit swaps (controller reprogramming) |
| Component-level BMS board repair + adaptive re-learn | PowerMore 250 retrofit approval |
| Physical cell/BMS/charge-port repair | Error-log/firmware writes, capacity certification, `.bpc` brand-profile config |

Source: https://open-battery.org/docs/bosch/smart-system/service-tools/

### 7.3 Locked SWD / flash readout on Bosch parts

No published ST-Link/JTAG dump of a Bosch BDU or Bosch BMS exists. The realistic extraction avenues, in order of probability of success:

1. **BMS board-level access** — SOIC-8/TSOP SPI NOR flash on the BMS may be readable in-circuit or desoldered (CH341A / XGecu T56 programmer + clip). This yields the BMS firmware, not the drive unit.
2. **CAN replay** — if you only need to *pass* authentication, replaying a captured valid 0x80/0x81 answer against a fixed challenge works until the challenge changes; see §10.4.
3. **MCU readout-protection bypass** — the STM32F1 FPB/reboot technique that works on the Specialized TCU (PicoPwner) is *chip-specific*; applying it to a Bosch part requires first identifying the part.
4. **Fault-injection / glitching** — ChipWhisperer-Husky on a Bosch BMS MCU is an open research direction; nothing public.

Board-access tooling: ST-Link V2 (genuine) or J-Link EDU, Hot-Air rework station, SOIC-8 SOP8 clip, XGecu T56, Ghidra for subsequent analysis.

---

## 8. Speed limiter derestriction

This is where most of the public "Bosch hacking" content lives, and almost all of it is **signal spoofing on the speed sensor**, not firmware work.

### 8.1 The 25 km/h lock — how it's implemented

- The drive unit computes road speed from **speed-sensor pulse frequency × configured wheel circumference**.
- The regional assist cutoff (EU 25 km/h, US 32 km/h / 20 mph, S-Pedelec 45 km/h) is a **compiled-in constant selected by a region profile** stored in configuration. `REGIO_SPEED_CONFIGURATION` resolves to a named class such as *"Europe, 45 km/h (S-Pedelec class)"* (rweijnen/bosch-bes3-reader).
- Above cutoff, assist tapers to zero.

### 8.2 Two fundamentally different approaches

```
┌──────────────────────────────────────────────────────────────────────┐
│ A. REGION PROFILE CHANGE (official firmware, "not a hack")           │
│    Dealer with DiagnosticTool 3 sets region = US → 32 km/h cutoff    │
│    ✅ display accurate, OTA continues, reversible, no limp mode      │
│    ⚠ logged on Bosch servers; legal only where 32 km/h class allowed  │
├──────────────────────────────────────────────────────────────────────┤
│ B. SPEED-SENSOR SPOOFING (dongles: BadassBox, Volspeed, SpeedBox,    │
│    PearTune, MTT)                                                    │
│    Device sits between speed sensor and drive unit; presents a      │
│    falsified pulse train so the motor thinks it is under the limit  │
│    ✅ works on locked firmware                                        │
│    ⚠ display under-reads above ~22 km/h, odometer wrong              │
│    ⚠ anti-tamper: repeat detections → limp mode → permanent restrict │
└──────────────────────────────────────────────────────────────────────┘
```

### 8.3 The signal-spoofing mechanics (real dongle behaviour)

Three device classes, distinguished by how many cables they expose (PLANET3's engineer write-up is the clearest taxonomy):

1. **Single-cable inline** (in series with speed-sensor lead only): passes true speed to 80% of limit (~20–23 km/h), then **clamps at that value**. Motor stays "under limit". Display shows a frozen ~22 km/h.
2. **Four-cable (sensor + motor + display)**: intercepts sensor→motor *and* motor→display, so the **display keeps showing true speed and distance** while the motor is lied to. Higher-end Volspeed/SpeedBox/Levociraptor-class behaviour.
3. **Mechanical (PLANET3)**: a **planetary gearset** replaces the magnet carrier, rotating the magnet **3× slower** than the wheel. Zero electronics, therefore **undetectable by the bike** — the limitation is detection by the *cadence-vs-speed map* (see §8.5).

Source (taxonomy + wheel-circumference math): https://www.planet3.bike/how-to-derestrict-an-electric-bike/

### 8.4 Wheel circumference math (why it works, and its detection risk)

```
V_displayed = C_configured × f_pulse
If C_configured is set to C_real/2  →  V_displayed = V_real/2  →  motor sees half speed
→ real cutoff ≈ 2 × 25 = 50 km/h, but odometer and display read half.
If C_configured = 800 mm (Bosch minimum was 2000 mm classic), bump ≈ 2.9×.
```

PLANET3 documents this explicitly, and EBT/forum threads confirm the Bosch side effect: **BES2 systems show half the real speed after an unlock**, and Smart System speedos stall around 22 km/h above the limit. Sources: https://www.planet3.bike/how-to-derestrict-an-electric-bike/ · https://forums.electricbikereview.com/threads/new-bosch-gen1-gen4-unlock-tool-no-chip-no-errors-full-reset.57879

### 8.5 The "rim magnet trick" and Smart System specifics

On **2020+ Gen4 / Smart System**, Bosch moved to a **rim magnet** (magnet in the rotor/rim, sensed by a pickup on the chainstay) instead of a spoke magnet. Consequences:

- A rim magnet rotates 1:1 with the wheel, so the same division trick applies — but the pickup and signal shape differ, and dongles must be **version-matched to the exact BDU**.
- **Vendors explicitly gate on BDU code** (BDU37, BDU38/BDU384Y, SX BDU3142–BDU3145) and on special cases: **ABS / ABS-Pro** and **e-Shift / Di2**. The only ABS-compatible rim-magnet solution per PearTune is the **PearTune MSO 4.0 Rim Magnet CX** (chip + simulator in motor compartment + *extra external speed sensor with spoke magnet*), approved to Bosch firmware 21.12.0.
- **VOLspeed V2 Rim Magnet** keeps the original rim magnet, adjustable max speed, but is **not** ABS-compatible.
- **Badass Box 5** is an external box for BDU37 / BDU38 rim magnet.
- **SpeedBox 1.4/1.5/1.6** cover SX and BDU38/Gen5.

Source: https://en.ebiketuningshop.com/blogs/motoren/bosch-smart-system-mit-felgenmagnet-fachwissen-and-tuning-optionen

### 8.6 Detection and anti-tamper (this is the real fight)

- **SpeedBox 1.0b detected twice on a Gen4 Smart System → limp mode; next detection said to be permanent restriction** — the bike must go to a Bosch dealer to clear it.
  https://www.emtbforums.com/threads/is-it-possible-to-unlock-hack-the-speed-limit-on-the-new-bosch-motor.48514
- Bosch's drive unit can sanity-check **cadence vs speed vs torque vs power vs current** — an "impossible" combination (e.g. 25 km/h with a 6 km/h sensor reading at 100 rpm in first gear) is flaggable. Levo Gen4 shows the same technique (25 s continuous-pedal cadence/speed map check): https://www.planet3.bike/levo-gen4-derestriction-with-planet3/
- **The region-profile change sidesteps detection** because it is the official firmware configuration, not a spoof: no mismatch exists to detect, OTA keeps working, and it is reversible.

### 8.7 Software / license-key routes (BES2 mainly)

- **EBT Unlock Key** — browser-based licence, USB through the display (Intuvia/Purion/Nyon/Kiox), Gen1–Gen4 **BES2**. No chip, reversible, but speedo reads half post-unlock on BES2. **BES3 support is BDU-specific** (Stage 1 → 32 km/h accurate; Stage 2 → 45 km/h with inaccurate display above ~22 km/h; ABS limited to Stage 1).
  https://www.emtbforums.com/threads/ebtsmart-unlock-key-for-e-bike-tuning-%E2%80%94-any-real-user-reviews.46768
- **Stunlocker** — software route requiring a **firmware downgrade** first.
  https://www.emtbforums.com/threads/ebtsmart-unlock-key-for-e-bike-tuning-%E2%80%94-any-real-user-reviews.46768
- **Grey-market DiagnosticTool / "region flash" services** — dealers or third parties with tool access flashing a US-region profile (25 → 32 km/h) remotely over TeamViewer in ~15 min, ~€40. Survives OTA until the next Flow update reverts it.
  https://emtbforums.com/threads/derestricting-bosch-smart-system.26351/page-30 · https://emtbforums.com/threads/bosch-smart-system-32km-h-unlock-via-remote-service-%E2%80%94-anyone-tried-it.48721

---

## 9. Throttle & power tuning

- **No published throttle mod for Bosch mid-drives.** The drive unit's assist is torque-sensor-driven by design; adding a thumb throttle means **falsifying the torque-sensor signal**, which the unit cross-checks against cadence and motor current. Endless Sphere's Gen4 modding thread has no successful external-throttle report: https://endless-sphere.com/sphere/threads/bosch-performance-line-cx-gen-4-modding.120142
- **Power increases** are confined to:
  - Official **Performance Updates** pushed via Flow (e.g. CX Gen5 85 → 100 Nm May 2025, → 120 Nm Performance Update 2.0 May 2026) — https://www.emtbforums.com/threads/ebtsmart-unlock-key-for-e-bike-tuning-%E2%80%94-any-real-user-reviews.46768
  - **Assist-mode / support-factor configuration** in the dealer tool (Extended Boost availability per BDU).
- **Range extenders:** Bosch's **PowerMore 250** is the sanctioned extender and requires **dealer retrofit approval** — a non-approved extender is rejected by the CAN shunt-current handshake between battery and motor (see §10).
  https://open-battery.org/docs/bosch/smart-system/service-tools/

---

## 10. BMS & charger handshake elimination ★

This is the heart of the request. Bosch runs **two separate handshakes**, and conflating them is the most common mistake in the field.

### 10.1 The two handshakes

```
┌─ HANDSHAKE 1: BMS ↔ DRIVE UNIT (battery authenticity) ─────────────┐
│                                                                     │
│   Drive Unit                                   Battery BMS         │
│      │  0x72  [challenge A] ───────────────────────▶ │              │
│      │  0x73  [challenge B] ───────────────────────▶ │              │
│      │                                              │ computes      │
│      │  0x80  [response A] ◀─────────────────────  │ answer        │
│      │  0x81  [response B] ◀─────────────────────  │               │
│      │  ... repeat every ~250 ms or assist is cut                    │
│                                                                     │
│   Fail ⇒ fault 591 "Authentication error" (or 530 "Battery fault") │
│   Same battery + same challenge = same answer, always.              │
│   Different battery + same challenge = different answer.            │
│   Algorithm: NOT publicly reversed.                                 │
└─────────────────────────────────────────────────────────────────────┘

┌─ HANDSHAKE 2: CHARGER ↔ BMS (charge-port gating) ──────────────────┐
│                                                                     │
│   Charge dock voltage = 0 V until a valid charger handshake.       │
│   The BMS controls the 36 V rail to the charge pins; the charger    │
│   must assert a 5 V identity/sense line to make the dock live.      │
│                                                                     │
│   Bosch "smart" chargers (2A/4A/6A) negotiate charge current and     │
│   SoC-limited tapering with the BMS over that same interface.       │
└─────────────────────────────────────────────────────────────────────┘
```

### 10.2 Handshake 1 — challenge-response, byte level

The reverse-engineering is concrete and publicly documented (gregyedlik/handshake, 63★):

- **Challenge = 0x72 + 0x73**, transmitted by the bike (drive unit), repeated periodically.
- **Answer = 0x80 + 0x81**, transmitted by the battery BMS.
- Both are **two-frame** messages; within each pair the first frame appears to *predict* the second.
- Verified behaviour: *challenges are the same toward different batteries; answers differ per battery; a given battery always returns the same answer to the same challenge.*
- Challenges **repeat** — but the cycle is long enough that "record everything and look up the answer" is impractical.
- The project's own status: *"I got stuck trying to learn how to generate an acceptable answer."*

Source (all quotes): https://github.com/gregyedlik/handshake

Failure semantics, from Bosch's own documentation via OpenBattery:
- **591 Authentication error** — official code; remedy is remove/reinsert/restart, i.e. a *legitimate* pack re-authenticates on reseat.
- **530 Battery fault** — official title; often glossed as "not recognised as an approved Bosch battery" but that is interpretation, not Bosch text.
- **540 is a temperature error, NOT authentication** — a widespread misconception.

https://open-battery.org/docs/bosch/smart-system/authentication/

There is also a **second, non-cryptographic check**: unauthorized range extenders and non-genuine packs are additionally rejected by a **CAN shunt-current handshake** between battery and motor — i.e. the BMS must report plausible pack current, not just a valid crypto answer.
https://open-battery.org/docs/bosch/smart-system/service-tools/

### 10.3 How to eliminate Handshake 1 (third-party battery / repaired BMS)

**Ranked by feasibility, honest about what works.**

#### Approach A — Keep the OEM BMS (the only reliable route)

If your goal is a **custom or repaired pack**, transplant the **original Bosch BMS** onto new cells. The BMS is the identity; the cells are commodity.

```
┌─────────────┐        ┌──────────────────┐        ┌──────────────┐
│ NEW cells   │──B+/B-─▶│ ORIGINAL Bosch   │──CAN──▶│ Drive Unit   │
│ (same chem) │  balance│ BMS board        │ 0x80/81│ accepts pack │
│             │  leads  │ (unchanged flash)│        │              │
└─────────────┘        └──────────────────┘        └──────────────┘
         ▲                        ▲
         │  CRITICAL:             │ keep 5 V rail and AFE intact;
         │  match series config   │ BES2 PowerPack does NOT self-brick,
         │  exactly or BMS faults │ PowerTube/BES3 "suicide BMS" DOES
```

- BES2 PowerPack BMS **survives cell disconnection** — independent re-cell market exists for this reason.
- PowerTube / smart-system packs: disconnecting cells can **brick** the BMS; plan for this.
- Keeping the OEM BMS preserves identity ⇒ re-authenticates with **no dealer step**.
  https://open-battery.org/docs/bosch/powerpack-bes2/

#### Approach B — Emulate the BMS (the "bypass module" approach) — *partially solved*

You need a CAN node that answers 0x72/0x73 with 0x80/0x81. Options, in order:

1. **Record-and-replay (works only against a fixed challenge).** Because a given battery returns the same answer to the same challenge, capturing a full handshake from a *real* Bosch battery of the same BDU family and replaying 0x80/0x81 will authenticate — **until the challenge changes**. Since challenges repeat on a long cycle, a large recorded corpus can cover a useful fraction of boots. Build the corpus with:
   ```bash
   candump -tz can0 | tee full_boot.log     # power-cycle the bike 50–200×, log each
   python3 parse_handshakes.py full_boot.log > challenge_answer_pairs.csv
   ```
   Reference recorder: https://github.com/gregyedlik/handshake/blob/master/main.py ; datasets: `list_scott.csv`, `list_badconnector.csv`.

2. **Lookup-table emulator.** An MCU (STM32/ESP32 + MCP2515 or native CAN) holds `{challenge: answer}` and responds on 0x80/0x81. This is the practical shape of a "BMS bypass module":
   ```
   ┌────────────┐   CAN H/L   ┌──────────────┐
   │ Drive Unit │◀───────────▶│ Emulator MCU │
   └────────────┘             │ - 0x72/73 in │
                              │ - dict lookup│
                              │ - 0x80/81 out│
                              │ - 250ms loop │
                              └──────────────┘
                                    ▲
                              MUST also fake
                              shunt-current + SoC + temp frames
                              or the current handshake rejects it
   ```
3. **Cryptographic solve** — **no public solution exists.** The answer-generation function remains unreversed (gregyedlik repo status). Treat this as an open research problem, not a purchasable tool.

> **Reality check:** no commercially available third-party BMS or "Bosch-compatible" pack exists with working write access. OpenBattery states plainly: *"There is no commercially available third-party equivalent with write access. A reverse-engineering project aimed at a compatible BMS confirmed the CAN challenge/answer IDs but couldn't generate an acceptable answer."*
> https://open-battery.org/docs/bosch/smart-system/service-tools/

#### Approach C — Digital ownership layer (often mistaken for auth failure)

Even a perfectly authenticating pack can be refused for **non-cryptographic** reasons:
- **Battery Lock** (Flow+ → Lock & Alarm): a locked pack only works on its associated bike. In another bike it provides **no motor support** — looks exactly like a battery fault.
- **Registered to another Flow account**: no motor support. Remedy is app release request → 48 h → dealer with ID/proof/ownership/system ID → **~3-day Bosch-side reset**.

Before concluding "the handshake defeated me," rule these out. https://open-battery.org/docs/bosch/smart-system/authentication/

### 10.4 Handshake 2 — charger ↔ BMS bypass ★ (fully solvable)

**This is the one you can eliminate cleanly.** The charge dock is **BMS-gated**: the dock reads **0 V until a valid handshake**, which is why a multimeter on the charge port tells you nothing useful.

**Bosch charger classes:**

| Charger | Behaviour | Bypass difficulty |
|---|---|---|
| **Standard / "dumb"** (2A, some 4A standard) | Applies voltage; BMS does the CC/CV and current limiting on the pack side | **Trivial** — a bench PSU set to 42.0 V (10S) with current limit works |
| **Smart 4A/6A** | Negotiates charge current & tapering with the BMS over the charge-port protocol | Needs the 5 V identity line asserted |
| **Smart System (BES3) charger** | Full digital negotiation, charge-state reporting | Needs 5 V sense + correct pin, but no crypto |

**The documented bypass — the Grin Cycle Satiator Rosenberger adapter:**

Grin Technologies sold an **XLR-to-Rosenberger** adapter for the Satiator explicitly described as: *"uses the straight version of the Rosenberger plug and has one of the signal pins connected to a **5 V supply**, making it compatible with Specialized ebikes and other factory ebikes using the Brose based drive system."* The **right-angle** Rosenberger connector does not fit the Specialized charge-port cavity — geometry matters.

https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html

The same principle applies to Bosch: **assert the 5 V identity/sense line on the correct charge-port pin, then present a current-limited CC/CV source.** Bosch battery packs are 36 V nominal, so a 10S pack wants **42.0 V CV** with current limited to ~0.5C.

```
BOSCH CHARGE-PORT HANDSHAKE BYPASS — WIRING SKETCH
(verify pinout on YOUR pack with a multimeter + scope; do not assume)

  Bench PSU (42.0 V CV, I-limit 2–4 A)
     │
     ├── V+ ───────────────▶ charge port  (+)  [through BMS MOSFET]
     ├── GND ──────────────▶ charge port  (−)
     │
     └── 5 V auxiliary ────▶ charge port  (sense / ID pin)
                                    │
                              BMS sees valid charger identity
                                    │
                              MOSFET enables 36 V rail to dock
                                    │
                              CC/CV charge proceeds under BMS control
```

**Critical cautions (engineering, not legal):**
- The BMS still does **cell balancing, over-voltage and thermal protection** — you are bypassing *identity*, not *safety*. Do not bypass the BMS.
- A **deeply discharged pack must not be slammed with charge** — deferred thermal-runaway risk. There is a controlled recovery path with a current-limited low-voltage pre-charge.
- Charging current above the pack's rating will cook marginal cells; respect the BMS-negotiated taper the smart charger would have used.

Sources: https://open-battery.org/docs/bosch/powerpack-bes2/ (BMS-gated dock, 0 V until handshake, deep-discharge warning) · https://open-battery.org/docs/bosch/smart-system/service-tools/ (non-genuine / unauthorised extenders rejected by shunt-current handshake)

### 10.5 Third-party battery support — summary

| Goal | Verdict | Route |
|---|---|---|
| Repair pack, keep capacity | ✅ Works | Re-cell **keeping OEM BMS** |
| Custom pack on Bosch bike | ⚠ Very hard | OEM BMS transplant, or BMS emulator with replayed answers (challenge-dependent) |
| Non-Bosch pack, plug & play | ❌ Refused | Fault 591 / 530; no commercial bypass exists |
| Range extender | ⚠ Dealer-only | Bosch PowerMore 250 with **retrofit approval**; third-party extenders rejected |
| Pack "dead" after swapping bikes | ⚠ Ownership, not auth | Battery Lock / Flow account — dealer reset |

### 10.6 Third-party charger support — summary

| Goal | Verdict | Route |
|---|---|---|
| Charge Bosch pack off-bike with bench supply | ✅ With 5 V sense asserted | CC/CV 42.0 V, I-limited; Rosenberger/Satiator-style 5 V pin |
| Use Grin Cycle Satiator on Bosch | ⚠ Adapter-dependent | Need Rosenberger-class adapter with 5 V on the ID pin; Grin **discontinued** the Specialized adapter Feb 2026 |
| Generic 36 V charger, no ID line | ❌ No charge | Dock stays at 0 V (BMS-gated) |
| 4A/6A smart charger substitution | ⚠ Possible | Negotiation is current/taper only — assert identity, respect BMS taper |
| charge2bike standard | 🔎 Watch | Bosch-backed attempt at a standardised charger interface (+ brand adapter cable) |

- Satiator details and adapter history: https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html
- charge2bike standardisation interview with Bosch: https://www.emtbforums.com/ams/a-new-standard-for-charging-ebikes-is-coming-a-quick-interview-with-bosch-charge2bike.122/

---

## 11. Third-party battery support (expanded)

1. **Same-generation genuine swap is plug-and-play** — a dealer confirms they swap batteries routinely; a **firmware-version mismatch** may prompt a **non-blocking** error and the bike runs normally.
2. **Swapped PowerTube may need ~5 minutes on the charger** to be re-recognised.
3. **Power off before swapping.**
4. A **different-generation** genuine pack is a different story — cross-generation compatibility is not guaranteed and may fault.
5. Non-genuine packs: refused (591/530) — see §10.3.

Source: https://open-battery.org/docs/bosch/smart-system/service-tools/

---

## 12. Third-party charger support (expanded)

- **Bosch "smart tech" in the pack manages charge rate**: on a 6A charger the **first ~50%** is at 6A, then the BMS tapers. This is why a bigger charger does not mean a proportionally faster full charge. https://www.emtbforums.com/threads/bosc-h-4a-or-6a-charger-worth-getting.22701/
- **Charge-port gating** is the whole game: the dock is dead until handshake (see §10.4). https://open-battery.org/docs/bosch/powerpack-bes2/
- **Partial charge (80%) for longevity** is a legitimate reason to use a programmable charger; the BMS accepts CC/CV once identity is asserted. https://ebikes.ca/tools/charge-simulator.html#benefits-of-partial-charge
- **Bosch-supported 80% mode** ships in recent firmware/Flow — use it before voiding anything.

---

## 13. Full install & use manual

### 13.1 Installing a Bosch speed-tuning dongle (Smart System, rim magnet workflow)

```
STEP 0  Identify. Read the BDU code off the drive-unit label / Flow app "System" page.
        BDU37 (Gen4 Smart) | BDU38 / BDU384Y (Gen5) | SX BDU3142–BDU3145
STEP 1  Check magnet type: spoke magnet vs rim/valve magnet.
STEP 2  Check specials: ABS / ABS-Pro, e-Shift / Di2, DualBattery.
STEP 3  Select the correct variant. Examples:
        - VOLspeed V2 Rim Magnet .......... non-ABS rim magnet, adjustable max
        - PearTune MSO 4.0 Rim Magnet CX ... ABS + e-Shift capable, fw 21.12.0
        - Badass Box 5 BDU37 / BDU38 ...... external box, rim magnet
        - SpeedBox 1.4/1.5 (SX), 1.6 (BDU38/Gen5)
STEP 4  Power bike OFF. Remove battery where the wiring route requires it.
STEP 5  Fit the module per its connector scheme (1-cable inline / 4-cable
        sensor+display / module+sensor for PearTune ABS).
STEP 6  Refit battery, power ON, verify normal boot with NO error code.
STEP 7  Configure via the module's app (BT) or wheel-movement programming.
STEP 8  Test: ride past the old cutoff, confirm the assist continues and note
        the display behaviour (under-read is expected for spoofing devices).
STEP 9  DO NOT update bike firmware via Flow afterwards — vendor: updates can
        block or disable tuning compatibility.
```

Source: https://en.ebiketuningshop.com/blogs/motoren/bosch-smart-system-mit-felgenmagnet-fachwissen-and-tuning-optionen · vendor firmware warning: https://www.crobikes.com/pages/levociraptor-installation

### 13.2 Updating firmware with the diagnostic tool (dealer, BES3)

```
1. Windows laptop, DiagnosticTool 3 installed, Partner Portal creds valid.
2. Connect USB-C (EB1212002H) from laptop to LED Remote / Kiox 300.
3. Tool auto-identifies eBike: model, motor BDU, battery serials.
4. Read error log / charge cycles / SoH FIRST (baseline).
5. Apply software update package (signed) — motor and/or battery.
6. Optionally set region profile (this is what changes 25 → 32 km/h).
7. Re-read faults; confirm no 591/530; run CapacityTester if pack capacity
   is the complaint.
8. Note: the session's telemetry (torque, temp, current, voltages, battery
   serials) is transmitted to Bosch.
```

Sources: https://open-battery.org/docs/bosch/smart-system/service-tools/ · https://b2b.bosch-ebike.com/us/en

### 13.3 Charging a Bosch pack off-bike with a bench supply (handshake-2 bypass procedure)

```
1. Identify pack: 10S (36 V nominal) → CV target 42.0 V. VERIFY cell count.
2. Inspect charge-port pins; identify V+, GND and the sense/ID pin.
3. Set PSU: CV = 42.0 V, current limit = 0.5C or less.
4. Assert 5 V on the sense/ID pin (through a current-limited 5 V source).
5. Connect V+/GND. Dock should now present voltage (BMS enabled the rail).
6. Charge; observe for cell imbalance (BMS may trip the charge early).
7. STOP on any heating, swelling, or repeated power-fault behaviour.
8. Never bypass the BMS itself — only its charger-identity gate.
```

---

## 14. Tools & software

| Tool | Class | Use | Link |
|---|---|---|---|
| DiagnosticTool 3 | Bosch dealer (credentialed) | Firmware, faults, region profile, capacity | https://b2b.bosch-ebike.com/us/en |
| PC diagnostic software 4.3.x | Bosch dealer (BES2) | Legacy equivalent | https://www.bosch-ebike.com/us/service/software-updates |
| CapacityTester (BCT3990 / EB12900005) | Bosch dealer | SoH / usable capacity | https://www.ridewill.com/p/en/bosch-eb12900005-battery-capacitytester-ebike-smart-system/1523865/ |
| Diagnostic USB cable EB1212002H | Accessory | Laptop → LED Remote (BES3) | https://www.bike24.com/p2855593.html |
| TL9400 USB dongle | Bosch dealer (BES2) | PC diag link | https://propelbikes.com/product/bosch-battery-capacity-tester-kit-included-usb-cable-power-cable-and-adapter-for-classic-powerpack-not-for-retail-sales/ |
| rweijnen/bosch-bes3-reader | Open, read-only | WebUSB BES3 enumeration incl. REGIO_SPEED_CONFIGURATION | https://github.com/rweijnen/bosch-bes3-reader |
| gregyedlik/handshake | Open research | Record/analyse 0x72/73→0x80/81 | https://github.com/gregyedlik/handshake |
| P6g9YHK6/Bosch-Battery-Can-Bus | Open hardware | MCP2515 + Arduino Uno battery CAN rig | https://github.com/P6g9YHK6/Bosch-Battery-Can-Bus |
| br-g/bosch-powerpack-diag | Open | BES2 PowerPack CAN diagnostics | https://github.com/br-g/bosch-powerpack-diag |
| brandonrc/bosch-ebike | Open | Protocol notes/experiments | https://github.com/brandonrc/bosch-ebike |
| jewwy/BoschCX | Open | CX-related experiments | https://github.com/jewwy/BoschCX |
| python-can / cantools / SavvyCAN | General CAN | Capture + decode + replay | — |
| CANable 2.0 (SLCAN) / PCAN-USB | Hardware | Bus tap | — |
| Grin Cycle Satiator | Third-party smart charger | Programmable charge, 5 V-ID Rosenberger adapter (discontinued) | https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html |
| EBT Unlock Key | Software licence | BES2 Gen1–4 unlock; BES3 BDU-specific stages | https://www.emtbforums.com/threads/ebtsmart-unlock-key-for-e-bike-tuning-%E2%80%94-any-real-user-reviews.46768 |

---

## 15. ASCII diagrams

### 15.1 Authentication state machine (Handshake 1)

```
                 ┌───────────────┐
 power-on ──────▶│  PRE-AUTH     │
                 └──────┬────────┘
                        │ DriveUnit sends 0x72, 0x73 (challenge)
                        ▼
                 ┌───────────────┐
                 │  AWAIT ANSWER │◀──────────┐
                 └───┬───────┬───┘           │
     0x80/0x81 valid │       │ no/invalid    │ 250 ms tick
                     ▼       ▼               │
              ┌──────────┐ ┌──────────────┐  │
              │  ASSIST  │ │ FAULT 591/530│  │
              │  ENABLED │ │ assist OFF   │  │
              └────┬─────┘ └──────────────┘  │
                   │ periodic re-confirm      │
                   └──────────────────────────┘
```

### 15.2 Charger gate

```
  Charger ──V+─────────────┐
          ──GND────────────┤  ┌──────────────┐
          ──5V ID──▶ gate ─┴─▶│ BMS gate     │──▶ 36 V rail to cells
                               │ (MOSFET)     │
                               └──────┬───────┘
                        no 5 V ID ────▶ rail OFF (dock = 0 V)
                        5 V ID ok ────▶ rail ON  (CC/CV charge)
```

### 15.3 Speed-sensor spoof positions

```
[Speed sensor]──(pulse)──[DONGLE]──(fake pulse)──[Drive Unit]──▶[Display]
                            │                          │
                            └──────────┬───────────────┘
                                4-cable type also taps
                                motor→display so the
                                DISPLAY shows true speed
```

---

## 16. References

1. gregyedlik/handshake — Bosch CAN challenge-response, 0x72/0x73 → 0x80/0x81 — https://github.com/gregyedlik/handshake
2. OpenBattery — Authentication & post-repair clearance (591/530/540, 250 ms re-confirm) — https://open-battery.org/docs/bosch/smart-system/authentication/
3. OpenBattery — Service tools & diagnostic ecosystem (DiagnosticTool 3, region not settable in tool, shunt-current handshake) — https://open-battery.org/docs/bosch/smart-system/service-tools/
4. OpenBattery — BES2 PowerPack start-here (BMS-gated dock 0 V until handshake, suicide BMS scope) — https://open-battery.org/docs/bosch/powerpack-bes2/
5. OpenBattery — Internal architecture & BMS (Bosch discloses no BMS IC vendors) — https://open-battery.org/docs/bosch/smart-system/architecture
6. rweijnen/bosch-bes3-reader — BES3 USB enumeration incl. REGIO_SPEED_CONFIGURATION — https://github.com/rweijnen/bosch-bes3-reader
7. P6g9YHK6/Bosch-Battery-Can-Bus — MCP2515 + Arduino Uno battery CAN rig — https://github.com/P6g9YHK6/Bosch-Battery-Can-Bus
8. br-g/bosch-powerpack-diag — BES2 CAN diagnostics — https://github.com/br-g/bosch-powerpack-diag
9. brandonrc/bosch-ebike — https://github.com/brandonrc/bosch-ebike
10. jewwy/BoschCX — https://github.com/jewwy/BoschCX
11. PLANET3 — How to derestrict an electric bike (device taxonomy, wheel-circumference math) — https://www.planet3.bike/how-to-derestrict-an-electric-bike/
12. PLANET3 — Levo Gen4 derestriction (cadence/speed map detection, 25 s sampling) — https://www.planet3.bike/levo-gen4-derestriction-with-planet3/
13. E-Bike Tuning Shop — Bosch Smart System rim magnet: expertise & tuning options (BDU gating, ABS/e-Shift) — https://en.ebiketuningshop.com/blogs/motoren/bosch-smart-system-mit-felgenmagnet-fachwissen-and-tuning-optionen
14. EMTB Forums — EBTsmart unlock key review thread (BES2 half-speed, BES3 stages, fw pinning) — https://www.emtbforums.com/threads/ebtsmart-unlock-key-for-e-bike-tuning-%E2%80%94-any-real-user-reviews.46768
15. EMTB Forums — Is it possible to unlock the new Bosch motor? (SpeedBox limp mode, region route) — https://www.emtbforums.com/threads/is-it-possible-to-unlock-hack-the-speed-limit-on-the-new-bosch-motor.48514
16. EMTB Forums — Derestricting Bosch smart system (region flash via DiagnosticTool 3) — https://emtbforums.com/threads/derestricting-bosch-smart-system.26351/page-30
17. EMTB Forums — Bosch Smart System 32 km/h unlock via remote service — https://emtbforums.com/threads/bosch-smart-system-32km-h-unlock-via-remote-service-%E2%80%94-anyone-tried-it.48721
18. EMTB Forums — USA software on Bosch Gen5, safe or lock? — https://emtbforums.com/threads/usa-software-on-bosch-gen5-%E2%80%94-safe-or-does-it-lock-the-bike.45306/post-692506
19. ElectricBikeReview — EBT Unlock Key Gen1–Gen4 — https://forums.electricbikereview.com/threads/new-bosch-gen1-gen4-unlock-tool-no-chip-no-errors-full-reset.57879
20. Endless Sphere — Bosch Performance Line CX Gen4 modding (no throttle success; "un-hackable") — https://endless-sphere.com/sphere/threads/bosch-performance-line-cx-gen-4-modding.120142
21. Grin Technologies — Cycle Satiator (Rosenberger adapter, 5 V on signal pin) — https://www.ebikes.ca/product info/grin-products/cycle-satiator.html → https://www.ebikes.ca/product-info/grin-products/cycle-satiator.html
22. EMTB Forums — Bosch 4A vs 6A charger (BMS manages rate, first ~50%) — https://www.emtbforums.com/threads/bosc-h-4a-or-6a-charger-worth-getting.22701/
23. EMTB Forums — charge2bike standardisation interview with Bosch — https://www.emtbforums.com/ams/a-new-standard-for-charging-ebikes-is-coming-a-quick-interview-with-bosch-charge2bike.122/
24. Bosch eBike — Performance Line CX / BDU codes — https://www.bosch-ebike.com/en/products/performance-line-cx
25. BiciFix — Bosch eBike motors guide (generation + BDU table) — https://bicifix.net/bosch-e-bike-motors-guide
26. linexo — Bosch CX Gen5 drive unit (BDU table, Gen4 vs Gen5) — https://www.linexo.de/magazin/teile-komponenten/bosch-cx-der-neue-bosch-performance-line-antrieb-gen5
27. EMTB Forums — Bosch CX Gen4 motor page (BDU450CX vs BDU374Y, internals) — https://www.emtbforums.com/bike-finder/motors/2
28. Bosch eBike Partner Portal — https://b2b.bosch-ebike.com/us/en
29. Bosch eBike — software updates index — https://www.bosch-ebike.com/us/service/software-updates
30. Bosch help center — DiagnosticTool & CapacityTester as service products (asset-asf-00339) — https://help.bosch-ebike.com/us/help-center/asset-asf-00339
31. Bosch help center — Error 591 Authentication error — https://help.bosch-ebike.com/en/help-center/error/591
32. Bosch help center — Battery already registered in another Flow account — https://help.bosch-ebike.com/za/help-center/asset-asf-00605
33. The Verge — Bosch Battery Lock rollout — https://www.theverge.com/2025/1/5/24336198/e-bike-battery-lock-bosch-anti-theft-date-ota
34. Home Assistant community — BES3/Purion CAN topology thread — https://community.home-assistant.io/t/bosch-ebike-flow-app-integration-bes3/586068?page=2
35. RobbyPee — Bosch Smart System BLE decoding — https://github.com/RobbyPee/Bosch-Smart-System-Ebike-Garmin-Android
36. Bosch Gen4 disassembly video — https://www.youtube.com/watch?v=Ho2mshbBfAA
37. bike24 — Diagnostic USB cable EB1212002H — https://www.bike24.com/p2855593.html
38. Ridewill — CapacityTester EB12900005 — https://www.ridewill.com/p/en/bosch-eb12900005-battery-capacitytester-ebike-smart-system/1523865/
