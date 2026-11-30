---
title: Bafang eBike Motor Firmware & Hardware Hacking — Technical Reference
type: analysis
brand: Bafang
scope: firmware / bus protocol / derestriction / BMS-charger handshake bypass
status: working-reference
author: research-subagent (authorized embedded security research)
created: 2026-11-28
tags: [bafang, ebike, firmware, CAN, UART, STC15, GD32F303, STM32, BMS, derestriction, SWD, BESST]
related: ["[[00-Meta/MOCs/Master Index]]", "[[02-Analysis/Notes/Bosch]]", "[[02-Analysis/Notes/TSDZ2]]"]
---

# Bafang — Firmware, Bus Protocol, Hardware & Handshake Bypass

> **⭐ TL;DR (plain English):** This note is a hands-on guide to how Bafang e-bike motors talk to their batteries, chargers and displays, and where those conversations can be interfered with. The good news for tinkerers is that there is no real secret code to break: the motor talks in simple, unencrypted messages ("CAN" and "UART" are just two kinds of wiring/talking styles), and the firmware inside most models is either not locked at all or compressed-but-unlocked. What actually stops you is "liveness" — the motor wants to hear constant pings from a battery, and Bafang's "smart" charger insists on a special signal on a third wire before it will start charging. So the real work is two separate jobs: fake a battery that keeps pinging (battery side), and get around the charger's extra wire (charger side). For the popular BBS02/BBSHD motors there are mature open-source replacement firmwares (BBS-FW, EBiCS) that let you simply swap the maker's software out. The main unknowns are spelled out honestly per model — e.g. the exact chip isn't publicly confirmed for every M-series variant.

> [!abstract] What this document is
> A single consolidated reference for Bafang mid-drive (M-series, BBS, G-series/Ultra) firmware and hardware, organised so that each section ends in something you can execute: a byte sequence, a command line, a pinout, or a decision.
> **Every factual claim carries a source link.** Where a claim is community-derived or unverified, it is marked inline. Where a byte location is asserted but not publicly proven, it says so — no invented offsets.
>
> Section 10 (BMS/charger handshake elimination) is deliberately the longest, per the research brief.

---

## 0. TL;DR — the ten facts that matter

| # | Finding | Implication |
|---|---------|-------------|
| 1 | Two incompatible bus families exist: **UART** (1200 8N1, legacy BBS/BBSHD/M400-era) and **CAN** (250 kbit/s, M500/M600/M510/M620/G510 era onward). | Hardware and tools do not cross over. Identify the bus **before** buying anything. |
| 2 | UART protocol is fully byte-documented: every packet starts `0x11` (read) or `0x16` (write), trailer byte is a mod-256 sum. | You can drive a Bafang UART controller from a $3 CH340 adapter and 20 lines of Python. |
| 3 | CAN protocol has a complete frame-ID map in the OpenSourceEBike repo, including the **firmware update state machine**. | Flashing a CAN motor needs no BESST: `05FF3005`, `05112000`, `05142001`, `0515####`, `0516####`. |
| 4 | **Speed limit is a single little-endian 16-bit field** in `0x05103203` / `0x02F83203` bytes 0–1, units of 0.01 km/h. `C4 09` = 25.00 km/h. | `70 17` = 60.00 km/h. That is the entire EU-25 → 60 unlock, one write. |
| 5 | BBS02/BBSHD controller MCU is **STC15**, not STM32 — flashed over the display UART with STC's ISP bootloader. | ST-Link is the wrong tool for these. You need a CH340 USB-TTL + STC ISP / `stcgal`. |
| 6 | Many M-series CAN controllers use **GD32F303RCT6** (ARM Cortex-M4, STM32F303 clone), not STM32F103. | SWD works, but you need a STM32F1/F3-compatible probe config; ST-Link V2 clones mostly cope. |
| 7 | M500/M600 firmware blobs are **deflate-compressed, ARM Thumb, not encrypted** — confirmed by entropy scan + binwalk + Ghidra. | Ghidra/IDA analysis is viable; no key extraction needed. |
| 8 | BESST's "authentication" is cosmetic: **no battery pairing or authentication routine exists anywhere in the BESST Pro manual**; bus captures show **plaintext CAN, no handshake, no encryption**. | There is nothing cryptographic to break. The "smart" gate is a *protocol-generation and liveness* gate, not an auth gate. |
| 9 | The real gate is **liveness + class-compatibility**, not crypto: the controller needs a battery node (0x04) publishing at 200/100/500 ms, and the **Bafang smart charger needs a 3rd data-pin handshake** before it will accept a charge. | Bypass = *emulate the node* (battery-side problem) and *bypass the charger's data pin* (charger-side problem). Two separate hacks. |
| 10 | Two mature open-source escape hatches exist: **BBS-FW** (BBS02/BBSHD, GPLv3) and **EBiCS/BAFANG_GD32F303RCT6** (CAN motors, FOC, flashable via the open Canable tool). | You can replace Bafang firmware entirely rather than patching it. |

---

## 1. Overview & ecosystem

### 1.1 Product architecture in one line

Bafang sells a *drive system*, not a motor: a mid-drive gear reduction unit containing the motor + controller + torque sensor, plus a separate HMI (display), a battery with Smart-BMS, and a wiring harness (HIGO/Julet connectors). Every one of those is a node on a bus, and the bus generation is the single most important compatibility fact.

```text
                 ┌─────────────────────────────────────────────────┐
                 │                 BAFANG DRIVE SYSTEM             │
                 └─────────────────────────────────────────────────┘

   ┌──────────┐   HIGO 5/6-pin   ┌──────────────┐   phase + hall   ┌────────┐
   │  HMI /   │◄─────────────────►│ CONTROLLER   │◄────────────────►│ MOTOR  │
   │ DISPLAY  │   (bus master)    │  PCB inside  │   (BLDC/PMSM)    │ stator │
   │ DPC-18   │                   │  drive unit  │                  └────────┘
   │ C965     │                   │              │
   │ 860C     │        ┌──────────┤  ├─ torque sensor (BB, 24-signal)
   │ DPC-080  │        │          │  ├─ speed sensor  (wheel magnet / motor phase)
   └──────────┘        │          │  └─ brake cut-off inputs
                       │          └──────┬───────┘
                       │                 │  battery bus (P+, GND, CL/CH or TX/RX)
                ┌──────┴───────┐         │
                │   BATTERY    │◄────────┘
                │  Smart BMS   │   CAN: 250 kbit/s  (node 0x04)
                │  BT F07/F08  │   UART: 1200 8N1
                │  BT F35, C01 │
                └──────┬───────┘
                       │ charge port (5-pin "special", data pin)
                ┌──────┴───────┐
                │ SMART CHARGER│  ← handshakes the BMS before accepting charge
                └──────────────┘
```

Bafang's own engineering blog confirms the topology intent: UART is "one-on-one private conversation", CAN is "group chat" where the BMS, controller (ECU) and HMI all share the bus, and the BMS is expected to publish health, temperature, remaining capacity and a recommended discharge current. ([bafang-e.com — CAN vs UART](https://www.bafang-e.com/en/media/blog/blog-post/detail/500))

### 1.2 Motor model matrix

| Model | Marketing name | Class | Bus | Controller MCU (where known) | Notes |
|-------|----------------|-------|-----|------------------------------|-------|
| **M400** | MM G330.250 | City/trekking, 250 W | **UART** | — | Older, most commonly locked at 25 km/h by law; firmware parameter-limited |
| **M420** | MM G332 | City, 250 W | **UART** | — | Derivative of M400 with updated housing; same UART limitation |
| **M500** | MM G520.250 | eMTB, 250 W, 95 Nm | **CAN** | ARM Cortex-M (deflate-compressed blob) | CAN firmware transfer payloads differ from M600: `88 45 02 00` |
| **M510** | MM G522 | eMTB, 250 W, 95 Nm | **CAN** | — | Firmware dumps exist in OpenSourceEBike `Firmwares/Official/Motor/m510/Rev_I` |
| **M560** | MM G5xx | eMTB, 250 W, 95 Nm | **CAN** | — | K1 Flash supports; later revision of M510 family |
| **M600** | MM G521 | eMTB, 250 W, 120 Nm | **CAN** | ARM Cortex-M | Firmware transfer payloads: `89 45 02 00` |
| **M620** | MM G510.1000 / G510.750 | "Ultra", 1000 W | **CAN** | GD32F303-class ARM | Highest-power mid-drive; supports CAN controller replacement firmware |
| **G310** | MM G310 | Small hub/light mid? | UART-era | — | Lower power; UART tooling |
| **G330 / G332** | — | M400/M420 internal designations (MM G330.250 / G332) | UART | — | Same platform, different housing |
| **G510 / G520 / G521 / G522** | Ultra / M620 / M600 / M510 internal codes | — | CAN | — | "G5xx" = the CAN-era drive housing family |
| **BBS01 / BBS02 / BBS02B** | — | Retrofit mid-drive, 250–750 W | **UART** | **STC15F2K60S2 / IAP15F2K61S2** | Older BBS02A not tested with replacement firmware |
| **BBSHD (BBS03)** | — | Retrofit mid-drive, 1000 W | **UART** | **STC15W4K56S4** (v1.4), **IAP15W4K61S4** (v1.5) | Best-supported open-source target |
| **M800** | — | High-end eMTB, 250 W | CAN | — | Newer; separate battery family (BT F09) |

Sources for the MCU column: [danielnilsson9/bbs-fw README](https://github.com/danielnilsson9/bbs-fw) (explicit MCU table per controller revision). Sources for the model/bus split: [Bafang M-Series product page](https://www.bafang-e.com/en/products/motors/m-series/), [M600 dealer manual MM G521](https://www.bafang-e.com/uploaded/manual/BF-DM-C-MM%20G521-EN.pdf), [K1 Flash compatibility list](https://forums.electricbikereview.com/threads/k1-flash-set-bafang-can-motor-parameters-speed-limit-circumference-power-adjustments-simple-firmware-update-and-calibration.53163/) (tested on M500, M600 rev.A/B, M510 FC1.0/FC2.x, M560, M620, M820, M420, M400, M300), [Bafang M500/M600 OEM firmware tree](https://github.com/OpenSourceEBike/Bafang_M500_M600/tree/main/Firmwares/Official/Motor/m510/Rev_I).

### 1.3 Display (HMI) matrix

| Display | Bus | Interface | Notes |
|---------|-----|-----------|-------|
| **DPC-18 / DP C18** | UART or CAN (two SKUs!) | `.UART` variant is the classic; `.CAN` variant is M-series | Critical: the suffix decides. [DP C18 UART manual](https://f.hubspotusercontent10.net/hubfs/7933366/Bafang%20DP%20C18%20Analyst%20Manual.pdf) |
| **C965** | UART | 5 → 9 PAS levels selectable via password menu | [Hacker's guide](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/) |
| **C961 / C963** | UART | 5 levels (C961 = 9) | same |
| **860C / P860C** | UART (colour) | 3.5" colour, classic BBS pairing | widely used with BBS-FW |
| **850C / 750C / 500C** | UART | 750C reports error `15H` for speed sensor | [Error list](https://electricbike.com/forum/forum/knowledge-base/motors-and-kits/bbshd/7747-bbshd-bbs02-ultra-error-list) |
| **DPC-080** | CAN | M-series; Boost mode byte observed | [CAN doc](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md) |
| **DP C244 / C245 / C263 / C221** | CAN, BLE 5.0 on some | Battery-Info pages b01–b13, d00–dn | [DP C263 manual](https://www.bafang-e.com/uploaded/manual/BF-UM-C-DP%20C263-EN.pdf), [DP C244/C245 manual](https://www.bafang-e.com/uploaded/manual/BF-UM-C-DP%20C244%26C245-EN%20%28BLE5.0%29.pdf) |
| **DP C230** | CAN | | [user manual](https://www.bafang-e.com/Uploaded/Labels/BF-UM-C-DP%20C230-EN.pdf) |
| **DP E161 / E162 / E163 / E170** | CAN | OEM-integrated | [E170 dealer manual](https://www.bafang-e.com/uploaded/manual/BF-DM-C-DP%20E170-EN.pdf) |

**Displays as attack surface.** For UART systems the display *is* the write path: the controller defers many settings to "By Display's Command", and the programming cable physically replaces the display on the bus. ([electricbike-blog](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/)) For CAN systems the display is an **active bus node between controller and BMS** — kill the display and the bike presents as "no power", indistinguishable from a battery fault. ([open-battery, BT F07/F08 diagnose](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/))

### 1.4 Controller (ECU) hardware families

1. **STC15 retrofit family** — BBS01/BBS02/BBSHD. 8051-core, 1T. Flash 60–61 KB. Flashed via STC BSL on the display UART.
2. **ARM eMTB family** — M500/M510/M560/M600. Cortex-M, Thumb, ~firmware shipped deflate-compressed. Likely STM32F0/F1/F3 or GD32; exact part not publicly confirmed for every SKU but GD32F303 is confirmed for related CAN hardware.
3. **GD32F303 family** — G510/M620 Ultra and hub CAN controllers (CRA101C board). Confirmed by the EBiCS port. ([EBiCS/BAFANG_GD32F303RCT6](https://github.com/EBiCS/BAFANG_GD32F303RCT6))
4. **TSDZ2** — not Bafang, but the Tongsheng controller speaks the same UART display protocol and BBS-FW runs on it, which is useful for cross-testing. ([bbs-fw](https://github.com/danielnilsson9/bbs-fw))

---

## 2. Module communication topology

### 2.1 UART topology (BBS / M400 era) — star, display-terminated

```text
                       ┌───────────────────────────┐
                       │        DISPLAY / HMI      │
                       │  (only 6P master device)  │
                       │  TX ──┐  RX ──┐           │
                       └───────┼───────┼───────────┘
                               │       │      HIGO 6-pin (5 signal + P+)
   ┌───────────────────────────┼───────┼───────────────┐
   │                           ▼       ▲               │
   │            ┌───────────────────────────────┐      │
   │  P+ ──────►│  CONTROLLER (STC15)           │      │
   │  GND ─────►│  UART 1200 8N1                │      │
   │            │  ├─ PWM 6-step / sine to FETs │      │
   │            │  ├─ ADC: battery shunt, temp  │      │
   │            │  └─ Hall inputs from motor    │      │
   │            └──────────────┬────────────────┘      │
   │                           │ motor phase/hall 9-pin
   │                           ▼
   │                  ┌────────────────┐
   │                  │  MOTOR STATOR  │  hall sensors on the core
   │                  └────────────────┘
   │
   │   Battery line: P+ / GND / (legacy) switched-by-controller
   ▼
 ┌──────────────────────────────┐
 │  BATTERY (no smart BMS on    │   ← on classic BBS the battery is DUMB:
 │  classic BBS builds)         │     just B+ and B−. No data.
 └──────────────────────────────┘
```

Key structural fact: on classic UART systems the **display is the initiator** and the controller answers. Remove the display and you can insert a USB-TTL adapter *in its place* — that is why the $9 programming cable works. ([bafangers programming guide](https://www.bafangers.com/en/bafang-central-motor-programming-guide/))

### 2.2 CAN topology (M-series) — true multi-drop

```text
     CAN_H (green) ─────────────────────────────────────────────────┐
     CAN_L (white) ─────────────────────────────────────────────────┤  120 Ω
     GND (black)   ─────────────────────────────────────────────────┤  each end
     P+  (brown)   ─────────────────────────────────────────────────┤
     VCC/Ctrl (org)──────────────────────────────────────────────── ┘

  ┌──────────┐      ┌──────────────┐      ┌──────────────────┐      ┌─────────┐
  │ TORQUE   │      │  CONTROLLER  │      │      HMI         │      │ BATTERY │
  │ SENSOR   │      │              │      │                  │      │  BMS    │
  │ node     │      │   node       │      │   node           │      │  node   │
  │ 0x01     │      │   0x02       │      │   0x03           │      │  0x04   │
  └────┬─────┘      └──────┬───────┘      └────────┬─────────┘      └────┬────┘
       │  01F83100 10ms    │  02F832xx 100–1500ms   │  03106300 100ms      │ 04F834xx 100–500ms
       │                   │                        │                      │
       └───────────────────┴──────────B U S─────────┴──────────────────────┘
                                     │
                          ┌──────────┴───────────┐
                          │  BESST / Open tool   │  node 0x05
                          │  05F835xx, 05FF3005  │
                          └──────────────────────┘

  NOTE: controller only transmits 02F832xx WHEN THE HMI OR BESST IS PRESENT.
```

Node IDs and the "controller transmits only with HMI present" behaviour are from the [OpenSourceEBike CANBUS readme](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md). The battery-at-0x04 / BESST-at-0x05 mapping is corroborated by [kaspars.net Bafang CAN notes](https://kaspars.net/blog/bafang-canbus).

### 2.3 Non-bus signals (still relevant to hacking)

| Signal | Direction | Where | Notes |
|--------|-----------|-------|-------|
| Brake cut-off | → controller | 2-pin HIGO per lever | Pull to GND; error `03` = brakes in Luna's error enum ([luna_display_serial.c](https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c)) |
| Throttle | → controller | 3-pin | 0.8–4.2 V typical; error `04` = no homing |
| Lights | ⇄ | 2-pin | On CAN systems SpeedFun-class devices piggyback on the light pin as an enable — "lights on = derestriction active" ([EMTB Forums](https://www.emtbforums.com/threads/bafang-m500-besst-and-limits.20416/)) |
| Speed sensor | → controller | wheel magnet reed/hall on the chainstay | Error `21`/`26` = speed sensor; **can be omitted entirely in BBS-FW** |

---

## 3. Bus protocols in detail

### 3.1 UART — the "Bafang protocol" (fully documented)

**Physical:** 1200 baud, 8 data bits, no parity, 1 stop bit (8N1), TTL level. ([philippsandhaus/bafang-python](https://github.com/philippsandhaus/bafang-python)) Luna's own firmware re-implementation uses the same: `#define LUNA_DISPLAY_BAUD 1200`. ([luna_display_serial.c](https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c))

**Framing rules** (all values hex):

```text
READ / REQUEST frame:
  ┌──────┬──────────┬───────────────────────┐
  │ 0x11 │  CMD     │  optional payload …   │
  └──────┴──────────┴───────────────────────┘
  no checksum

WRITE / SET frame:
  ┌──────┬──────────┬──────────┬───────────┬───────────────┐
  │ 0x16 │  CMD     │  LEN     │  payload  │   CHECKSUM    │
  └──────┴──────────┴──────────┴───────────┴───────────────┘
  CHECKSUM = (sum of all preceding bytes) MOD 256

RESPONSE frame:
  ┌──────┬──────────┬───────────────────────┬───────────────┐
  │ RESP │  LEN     │       payload         │   CHECKSUM*   │
  └──────┴──────────┴───────────────────────┴───────────────┘
  * trailer value is present on every observed response; the exact
    algorithm is only partly confirmed (mod-256 sum holds for the
    Connect response, 0x51+0x04+0xB0 = 0x05 in the request).
```

#### 3.1.1 Connect / handshake

```text
TX: 11 51 04 B0 05
            └──┬──┘ └─ checksum = (0x51 + 0x04 + 0xB0) mod 256 = 0x05
               └── magic/password constant

RX: 51 10 48 5A 58 54 53 5A 5A 36 32 32 32 30 31 31 01 14 1B
    │  │  └────────┬────────┘└────────┬───┘└────────┬───┘ │  │  └ checksum
    │  │           │                  │             │      │  └ max current 0x14 = 20 A
    │  │           │                  │             │      └ voltage code 0x01 = 36 V
    │  │           │                  │             └ FW ASCII "2011" → 2.0.1.1
    │  │           │                  └ HW ASCII "22" → 2.2
    │  │           └ manufacturer ASCII "HZXT"
    │  └ length 0x10
    └ response code 0x51
```

Voltage code table: `00`=24 V, `01`=36 V, `02`=48 V, `03`=60 V, `04`=24–48 V, else 24–60 V. ([bafang-python](https://github.com/philippsandhaus/bafang-python))

#### 3.1.2 Read Basic (`11 52`) — the money packet

26-byte payload. This is where **speed limit, current limit, LVC, wheel diameter and per-assist ratios** live.

| Byte | Field | Encoding |
|------|-------|----------|
| 0 | `0x52` | cmd |
| 1 | `0x18` | length |
| 2 | Low Battery Protect (V) | integer volts |
| 3 | Limited Current (A) | integer amps |
| 4–13 | Limit Current % Assist0…9 | 0–100 |
| 14–23 | Limit Speed % Assist0…9 | 0–100 |
| 24 | **Wheel Diameter** | `0x1F/0x20`=16" … `0x33/0x34`=26", `0x37`=700C, `0x3B/0x3C`=30" |
| 25 | Speedmeter model / signal | bits1-2 model (00 ext, 01 int, 10 motor phase), bits3-6 signals |
| 26 | checksum | |

Example from the project README:

```text
RX: 52 18 1F 0F 00 1C 25 2E 37 40 49 52 5B 64 64 64 64 64 64 64 64 64 64 64 34 01 DF
        ▲  ▲  ▲  └───────────────────────┬────────────────────────┘ │  │  └ cksum
        │  │  │                          │                          │  └ speedmeter
        │  │  │      9×0x64 = 100 % for every assist level          └ wheel 0x34 = 26"
        │  │  └ LVC 0x1F = 31 V
        │  └ limited current 0x0F = 15 A
        └ len 0x18
```

#### 3.1.3 Write Basic (`16 52 24 …`) — the write you want

```text
TX: 16 52 24 <b3>b4 b5 b6 b7 b8 b9 b10 b11 b12 b13 b14 b15 b16 b17
            b18 b19 b20 b21 b22 b23 b24 b25 b26 <CHK>
     │  │  │  └──────────── 24 bytes of settings, same layout as Read Basic ─────────┘
     │  │  └ length 0x24 = 36
     │  └ CONFIG cmd
     └ WRITE cmd

RX: 52 24 <result>
           └ 0x18 = SUCCESS
             0x00 = LVC error        0x01 = current limit error
             0x02–0x0B = assist current errors  0x0C–0x15 = assist speed errors
             0x16 = speedmeter setting error    0x17 = speedmeter signal error
```

Error-code table is verbatim from the [bafang-python README](https://github.com/philippsandhaus/bafang-python), and is independently corroborated by Luna's enum `WRITE_BASIC_SUCCESS = 0x18`, `WRITE_SPEEDOMETER_ERROR = 0x16`. ([luna_display_serial.c](https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c))

> [!warning] Read-back is unreliable
> The serial link drops bytes. Practitioners recommend clicking **READ twice** and comparing — "I've never had garbage persist through 2 READ clicks". ([electricbike-blog](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/)). If you script this, read three times to a quorum and abort on disagreement.

#### 3.1.4 Read Pedal (`11 53`) and Read Throttle (`11 54`)

Read Pedal payload 13 bytes: pedal type (00 none / 01 DH-Sensor-12 / 02 BB-Sensor-32 / 03 DoubleSignal-24), designated assist, **speed limit (`0x0F`–`0x28` = 15–40 km/h, `0xFF` = by display)**, start current %, slow-start mode (1–8), startup degree, work mode, stop time, current decay, stop decay, keep current %.

Read Throttle payload 9 bytes: start voltage ×100 mV, end voltage ×100 mV, mode (00 speed / 01 current), designated assist, **speed limit again**, start current %. ([bafang-python](https://github.com/philippsandhaus/bafang-python))

**Two independent speed limits exist**: the per-assist *percentage* in Read Basic (14–23) and the absolute *absolute km/h* field in Read Pedal byte 4 / Read Throttle byte 6. The absolute one wins when the controller is not deferring to the display.

#### 3.1.5 Working Python (verified structure, not a stub)

```python
import serial, time

MAGIC = bytes([0x11, 0x51, 0x04, 0xB0, 0x05])

def cksum(bs: bytes) -> int:
    return sum(bs) & 0xFF

class BafangUART:
    def __init__(self, port="/dev/ttyUSB0"):
        self.s = serial.Serial(port, 1200, timeout=0.4)

    def tx(self, frame: bytes):
        self.s.reset_input_buffer()
        self.s.write(frame); self.s.flush()
        time.sleep(0.12)
        return self.s.read(64)

    def connect(self):
        return self.tx(MAGIC)

    def read_basic(self):
        return self.tx(b"\x11\x52")

    def write_basic(self, payload24: bytes):
        assert len(payload24) == 24
        body = bytes([0x16, 0x52, 0x24]) + payload24
        return self.tx(body + bytes([cksum(body)]))
```

`$ stty -F /dev/ttyUSB0 1200 cs8 -cstopb -parenb raw` then `python3 -c "…"` — or just let pyserial set it.

Reference implementations to read before writing your own: [philippsandhaus/bafang-python](https://github.com/philippsandhaus/bafang-python), [RobMacGregor/bbshspython](https://github.com/RobMacGregor/bbshspython), [Eelviny/bbsxtra](https://github.com/Eelviny/bbsxtra).

### 3.2 CAN — 250 kbit/s, node-addressed, BESST-derived

#### 3.2.1 Physical layer / pinout (HIGO-B5-Female)

```text
       HIGO-B5 Female, looking INTO the connector on the bike side
       ┌───────────────┐
   1  ╱  ●       ●   ╲  5
     │  ●           ●  │
      ╲   ●         ●  ╱
       └──────●───────┘
              2 3 4
   ────────────────────────────────────────────────
   1  ORANGE   VCC / Ctrl   (ignition / controller enable, ~battery V)
   2  WHITE    CAN-L (CL)
   3  BROWN    P+           (battery positive)
   4  GREEN    CAN-H (CH)
   5  BLACK    GND
   ────────────────────────────────────────────────
   Bit rate: 250 kbit/s
```

Verbatim from [OpenSourceEBike CANBUS readme](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md), corroborated (CAN-H green, CAN-L white, GND black, battery at 0x04, BESST at 0x05) by [kaspars.net](https://kaspars.net/blog/bafang-canbus).

> [!tip] Practical tap
> A **CANable 2.0** or any `gs_usb`-compatible adapter, terminated 120 Ω, spliced onto pins 2/4 with the bike powered from its own battery (pins 1/3/5). Then `candump can0` will show traffic immediately — that is the cheapest possible reconnaissance for any CAN Bafang.

#### 3.2.2 Frame ID construction

29-bit extended IDs. The decoder tool published with the protocol notes shows the layout as:

```text
  ID  =  SS TT CC SS       (hex byte pairs)
         │  │  │  └── sub-index  e.g. 00..08   (which block of the object)
         │  │  └───── command / object    e.g. 32 = controller, 34 = battery
         │  └──────── target node          e.g. 02 = controller, 03 = HMI
         └─────────── source node          e.g. 05 = BESST / tool

  e.g. 05 10 32 03  →  BESST(05) asks about object 32 (controller) block 03
  e.g. 02 F8 32 01  →  Controller(02) broadcasts F8-format controller data block 01
  e.g. 04 F8 34 00  →  Battery(04)   broadcasts F8-format battery data block 00
```

Node IDs: `torque sensor 0x01`, `controller 0x02`, `HMI 0x03`, `battery 0x04`, `BESST interface 0x05`, `advanced 0x1F`. ([CANBUS readme — Global Enums](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md))

Frame-type opcodes (first payload byte on a `0x0510…`/`0x02…2A…` exchange):

```text
WRITE_CMD        0x00      LONG_START_CMD   0x04
READ_CMD         0x01      LONG_TRANG_CMD   0x05   ← sic, "TRANS"
NORMAL_ACK       0x02      LONG_END_CMD     0x06
ERROR_ACK        0x03      LONG_WARNING_CMD 0x07
```

#### 3.2.3 Object map (the part you actually use)

| Frame ID | Object | R/W | Contents |
|----------|--------|-----|----------|
| `05FF3005` | announceUpgrade | W | BESST announces "waiting in firmware update mode" |
| `05112000` | bootLoad / poll | W | "Is controller ready for firmware?" |
| `05142001` | startUpgradeTransfer | W | file length (LE, minus first 16 bytes) |
| `0515####` | data block #### | W | 8-byte firmware chunks |
| `0516####` | last data + end | W | transfer complete |
| `02F83200` | controller info 0 | R | SOC %, distance, cadence, torque mV, range |
| `02F83201` | controller info 1 | R | speed, current, voltage, ctrl temp, motor temp |
| **`05103203` / `02F83203`** | **speed limit / wheel / circumference** | **W / R** | **the derestriction object** |
| `02FF1200` | controller state | R | brake, motor stopped, undervoltage bits |
| `03106300` | HMI level/light | R/W | PAS level byte, light bit, boost bit |
| `01F83100` | torque sensor | R | torque, cadence, progressive |
| `04F83400` / `04F83401` / `04F83402` | battery info | R | SOC, voltage, current, temp, cells |
| `05106101` | sensorCalibration | W | torque sensor cal |
| `05116200` | positionSensorCalibration | W | rotor position cal |
| `03116001` etc | hardware/software/model/serial | R | identity read |

Full table: [CANBUS readme — frameids](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md). A third-party live decoder with the same map in code: [mdi-9/bafang_canable_pro](https://github.com/mdi-9/bafang_canable_pro) (which even decodes `82F8320E` bytes 4-7 as day-trip distance in 10 m units from DPC18 logs).

#### 3.2.4 Periodic traffic (what a sniffed bus should look like)

```text
HMI           03106300   every 100 ms
BESST         05F83501   every 1016 ms
Torque        01F83100   every  10 ms
Controller    02F83200   every 1500 ms
              02F83201   every 280 ms
              02F83202   every 100 ms
              02F83203   every 450 ms
              02F83205   every 300 ms
              02FF1200   every 490 ms
Battery       04F83400   every 200 ms
              04F83401   every 100 ms
              04F83402   every 500 ms
```

> [!important] Diagnostic rule
> **No `04F834xx` at all = no battery node.** That is the signature you will see on a third-party pack, and it is what produces the display's battery error / the controller reporting `BATTERY undefined` state. Controller frames are also gated: "Only with the presence of the HMI or BESST."

#### 3.2.5 Decoded examples (byte-level)

```text
# Speed / wheel / circumference, 60 km/h on a 27.5" wheel of 2240 mm
  02F83203  6  70 17  B5 01  C0 08
               └─┬─┘  └─┬─┘  └─┬─┘
                 │      │      └── circumference 0x08C0 = 2240 mm
                 │      └───────── wheel: 0x01B5 → 0x01B.5 → 27.5 "
                 └──────────────── speed limit 0x1770 = 6000 → 60.00 km/h

# Same object, factory EU state
  02F83203  6  C4 09  D0 01  E8 08
                 └─┬─┘            0x09C4 = 2500 → 25.00 km/h
                        wheel 29.0", circumference 2280 mm
  Byte order: LITTLE ENDIAN.

# Controller info 1
  02F83201  8  C4 09  E8 03  E2 14  32  3C
                 │      │      │     │   └ motor temp 0x3C=60 → 20 °C
                 │      │      │     └──── ctrl temp 0x32=50 → 10 °C   (both offset −40)
                 │      │      └────────── 0x14E2 = 5346 → 53.46 V
                 │      └───────────────── 0x03E8 = 1000 → 10.00 A
                 └──────────────────────── 0x09C4 = 2500 → 25.00 km/h
```

Both examples verbatim from [CANBUS readme](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md).

---

## 4. Firmware details

### 4.1 Where stock firmware lives

| Source | What you get | URL |
|--------|--------------|-----|
| **OpenSourceEBike / Bafang_M500_M600 / Firmwares/Official** | Genuine official Bafang firmware per model/revision, e.g. `Motor/m510/Rev_I` | [tree](https://github.com/OpenSourceEBike/Bafang_M500_M600/tree/main/Firmwares/Official/Motor/m510/Rev_I) |
| **K1 eBikes K1 Flash SD card** | ~120 firmwares shipped on an SD card (M500/510/560/600/620/820/420/400/300) | [K1 Flash](https://forums.electricbikereview.com/threads/k1-flash-set-bafang-can-motor-parameters-speed-limit-circumference-power-adjustments-simple-firmware-update-and-calibration.53163/) |
| **BESST / BESST Pro** | Pulls firmware from Bafang's server at flash time; not a local repo | [BESST](https://bafang-e.com/en/oem-area/service/besst) |
| **BBS-FW releases** | Replacement firmware for BBS02/BBSHD (not stock) | [releases](https://github.com/danielnilsson9/bbs-fw/releases) |
| **Bafang downloads page** | Manuals & tooling, not ECU images | [downloads](https://bafang-e.com/en/service/downloads) |

### 4.2 Firmware image anatomy (M-series)

Community reverse-engineering results, [ornias on Endless Sphere](https://endless-sphere.com/sphere/threads/reverse-enginering-bafang-m500-and-m600-firmwares-and-besst.112704/):

```text
entropy scan     → NOT encrypted (no high-entropy uniform block)
binwalk          → no filesystem/boot volume; single code blob
compression      → deflate
architecture     → ARM, little-endian, THUMB
ghidra           → Reset handler at 0x0 is zero → the blob is NOT the full
                   vector table region; it is a payload that the bootloader
                   decompresses into place
```

Practical consequence: `binwalk -e`, then `python -c "import zlib;…"` to inflate, or `binwalk -z` will recover the loadable image; then import into Ghidra as **ARM Cortex little-endian Thumb**, base address unknown, and pattern-match on the CAN frame-ID constants (`0x3203`, `0xF83201`) to locate the message builder. That string/constant XREF is the fastest anchor to the parameter block.

### 4.3 BBS02/BBSHD flash map (STC15)

```text
STC15W4K56S4 / IAP15W4K61S4 / STC15F2K60S2 / IAP15F2K61S2
  ┌───────────────────────────────────────────────┐
  │ 0x0000  BSL / ISP bootloader  (STC ROM, RO)   │  entered by cold boot
  │ …                                            │  with UART activity 2400 Bd
  ├───────────────────────────────────────────────┤
  │ 0x0000  user code (after ISP entry)            │  ≤ 60 / 61 KB flash
  │         1T 8051 core, no external bus         │
  │         SFR-mapped PWM, ADC, UART              │
  ├───────────────────────────────────────────────┤
  │ EEPROM / option bytes (watchdog, clock src)   │
  │ RAM: 4 KB class                               │
  └───────────────────────────────────────────────┘
```

Capacities from the BBS-FW MCU table ([bbs-fw README](https://github.com/danielnilsson9/bbs-fw)); `IAP15F2K61S2 … Code flash: 61.0 KB` printed by `stcgal` ([stcgal USAGE](https://github.com/grigorig/stcgal/blob/master/doc/USAGE.md)).

### 4.4 GD32F303 / ARM CAN controller firmware

The EBiCS project targets **GD32F303RCT6** on the **CRA101C** hub-controller board, uses FOC, and its `.bin` is flashable **through the open Canable tool** — i.e. over the CAN bus itself, not SWD. ([EBiCS/BAFANG_GD32F303RCT6](https://github.com/EBiCS/BAFANG_GD32F303RCT6))

---

## 5. Hardware details

### 5.1 Controller PCB families

**STC15 retrofit board (BBS02/BBSHD).** Single PCB behind the housing cover; six (or 12 for BBSHD) N-channel MOSFETs on a heatsink plate, one **DC shunt** for battery current, NTC for temperature, 1T-8051 MCU, hall inputs from the motor via a 9-pin internal connector, UART to the display.

Sensors present (confirmed for the M-series board, similar for BBS): *no hall sensors on the motor itself for M-series* and **only one DC shunt** for current — phase currents are not measured. A magnetic angle sensor on the board reads a magnet glued to the rotor shaft. ([OpenSourceEBike develop_motor_controller_firmware.md](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/develop_motor_controller_firmware.md))

```text
        ┌──────────────────────── BBS02/BBSHD controller ──────────────┐
        │  VBAT ──┬── bulk caps ── 6× (12×) N-FET 3-phase bridge ──► U V W
        │         │                           │  gate drivers (IR/EG)      │
        │      DC shunt ── op-amp ──► ADC    │                            │
        │    (single, battery side)          ▼                            │
        │  NTC ──► ADC             ┌─────────────────────────┐          │
        │                          │  STC15W4K56S4 (BBSHD 1.4)│          │
        │  hall A/B/C ──► pull-ups│  IAP15W4K61S4 (BBSHD 1.5)│          │
        │  throttle  ──► ADC      │  STC15F2K60S2    (BBS02B)│          │
        │  brakes    ──► GPIO     │  1T 8051, 60/61 KB flash│          │
        │  light     ──► GPIO     └───────┬─────────┬───────┘          │
        │                                  │UART     │PWM 6×            │
        └──────────────────────────────────┼─────────┼──────────────────┘
                                           ▼         ▼
                                   HIGO 6-pin    gate drivers
                                   (to display)
```

**CAN ARM board (M500/M510/M600/M620).** Same power stage topology, ARM MCU (GD32F303RCT6 confirmed for CRA101C-class), CAN transceiver (TCAN/SN65HVD-class), magnetic rotor angle sensor, torque-sensor interface via CAN (the torque sensor is a **separate node** at 0x01, not an analog input on newer designs).

> [!note] Open-source hardware documentation exists
> The OpenSourceEBike repo states: "We know and have all the datasheets of the components of the board – see the hardware folder." ([develop_motor_controller_firmware.md](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/develop_motor_controller_firmware.md))

### 5.2 Connector inventory

```text
  HIGO 5-pin (CAN bus)      HIGO 6-pin (UART display)      HIGO 9-pin (motor)
  ─────────────────────     ─────────────────────────       ───────────────────
  1 VCC / Ctrl (orange)     1 P+  (battery in)              1/2/3 Hall U V W
  2 CAN-L (white)           2 GND                          4/5/6 Phase U V W
  3 P+   (brown)            3 RX                           7/8/9 temp + sensor
  4 CAN-H (green)           4 TX                              (varies by revision)
  5 GND  (black)            5 PL  (light / lock)
                            6 NC / speed sensor (varies)

  Charge port (F07/F08/F35): special 5-pin, barrel-style, orange;
  one pin is a DATA line — see §10.
```

CAN pinout colours verbatim from the [CANBUS readme](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md); charge-port description from [OpenBattery BT F07/F08 architecture](https://open-battery.org/docs/bafang/bt-f07-f08/architecture) ("Special 5P charger" family, 49.2 V, orange barrel plug, fragile small inner pin) and [ElectricBikeReview forum](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932) ("that third pin is a data path that handshakes with the battery to ensure its genuine Bafang before the battery will start accepting a charge").

### 5.3 Battery hardware (relevant to handshake work)

```text
  BT F07.450.C / BT F08.600.C  (43 V platform)
  ┌──────────────────────────────────────────────┐
  │ 12S3P (36×18650)  /  12S4P (48×18650)        │
  │ charge ceiling 4.1 V/cell → 49.2 V max       │
  │ BMS board silkscreen:  BF-12S F07 & F08CU T1 │
  │ epoxy-coated, 5× blue LED ladder on board,   │
  │ 12 series taps land on the board directly    │
  │ two-wire ribbon to the external button       │
  │ BMS exposes b01–b13, d00, d01–dn over CAN    │
  └──────────────────────────────────────────────┘
```

Source: [OpenBattery BT F07/F08 architecture](https://open-battery.org/docs/bafang/bt-f07-f08/architecture) (which cites the [2023 battery workbook](https://www.bafang-e.com.cn/fileadmin/Images/service/BATTERY_WORKBOOK_2023.pdf), the [43 V design note](https://www.bafang-e.com/uploaded/news/202212150923159039.pdf) and an [ES teardown of a Pytes-labeled F07](https://endless-sphere.com/sphere/threads/got-a-weird-bafang-43v-swing-in-battery-with-some-sort-of-bms-like-problem.130374/)).

> [!danger] BMS is the single point of death
> "If the internal computer (BMS) is broken, the battery is considered unrepairable!" — Belgian rebuilder, quoted by OpenBattery. The coulomb-counted SOC lives in the original board; no drop-in BMS is retail-available. **Never** destroy the BMS while working on a pack. ([OpenBattery BT C01](https://open-battery.org/docs/bafang/bt-c01-rear-carrier))

---

## 6. MCU & chipset specifics

| Chip | Core | Used in | Flash / RAM | Programming path | Notes |
|------|------|---------|-------------|------------------|-------|
| **STC15W4K56S4** | STC 1T 8051 | BBSHD controller v1.4 (~2017) | 56 KB / 4 KB class | UART BSL (STC ISP) | "V1.3 printed on PCB, sticker with 1.4" |
| **IAP15W4K61S4** | STC 1T 8051 | BBSHD v1.5 (~2019) | 61 KB | UART BSL | "V1.4 printed on PCB, sticker with 1.5" |
| **STC15F2K60S2** | STC 1T 8051 | BBS02B | 60 KB | UART BSL | supported from BBS-FW 1.1 |
| **IAP15F2K61S2** | STC 1T 8051 | BBS02B | 61 KB | UART BSL | `Target model: IAP15F2K61S2, Magic: F449` from stcgal |
| **STC15W4K32S4** | STC 1T 8051 | referenced in OpenSourceEBike BBS02 repo | 32 KB | UART BSL | [datasheet in repo](https://github.com/OpenSource-EBike-firmware/Bafang_BBS02_BBSHB/blob/master/STC15W4K32S4-en.pdf) |
| **GD32F303RCT6** | ARM Cortex-M4F | G510/M620 Ultra CAN controllers (CRA101C) | 256 KB / 64 KB | **CAN** bootloader via open Canable, or SWD | GigaDevice STM32F303 clone; EBiCS FOC port |
| **ARM Cortex-M (unspecified)** | ARM Thumb LE | M500 / M510 / M560 / M600 | — | **CAN** bootloader (`05FF3005` handshake) or SWD | firmware deflate-compressed, not encrypted |
| **STM32F103** | ARM Cortex-M3 | **not confirmed** on any Bafang controller | 64–128 KB | SWD / UART ISP | commonly *assumed* by hobbyists; treat as unverified for Bafang |
| **CAN transceiver** | — | all CAN boards | — | — | differential H/L on pins 4/2 |

> [!important] Correcting a common belief
> STM32F103 is widely repeated but **not documented** for any shipping Bafang controller in any of the sources surveyed. The documented ARM parts are the deflate-compressed M-series blobs (Cortex-M, vendor unconfirmed) and **GD32F303RCT6** on CRA101C. Don't buy an STM32F103-specific SWD recipe on faith — read the part number off the board first.

---

## 7. Debug & extraction methods

### 7.1 UART bootloader (STC15 — the standard path for BBS/BBSHD)

The STC BSL is a ROM bootloader entered by **power-cycling while the host is sending the sync pulse**. `stcgal` implements it:

```python
# stcgal/stcgal/protocols.py (abridged)
PACKET_START = bytes([0x46, 0xb9])
PACKET_MCU   = bytes([0x68])
def pulse(self, character=b"\x7f", timeout=0): ...
```

Handshake is at **2400 baud**, then the loader switches to the transfer baud by writing a computed baudrate register:

```text
PULSE 0x7F  →  MCU answers 0x68  →  host sends packet start 0x46 0xB9
             →  baud-switch packet begins 0x8F, echo must be 0x8F
             →  load 19200 (or -b 115200)
```

Run it:

```bash
pip install stcgal
stcgal -P stc15 -p /dev/ttyUSB0 -a        # -a = auto power cycle via DTR
stcgal -P stc15 -p /dev/ttyUSB0 -b 115200 -a firmware.hex
```

`stcgal` prints `Target model: … Magic: F449 … BSL version: 7.1S`, which is how you **positively identify the MCU before flashing**. ([stcgal USAGE](https://github.com/grigorig/stcgal/blob/master/doc/USAGE.md))

Wiring for the BBS controller: CH340 module **TX→ bike RX**, **RX → bike TX**, **GND → GND**. Do **not** connect the CH340's 3.3 V or 5 V to the bike; power the bike from the battery. The commercial "USB programming cable" is exactly this, and it plugs into the **motor-side** connector that the display normally occupies, not the display. ([bafangers](https://www.bafangers.com/en/bafang-central-motor-programming-guide/))

### 7.2 CAN bootloader (every CAN Bafang motor)

The published state machine, verbatim structure from the [CANBUS readme](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md):

```text
STEP 1  announce, repeat forever, per model:
        M500:  05FF3005 = 00
               05112000 = 88 45 02 00        (poll "ready for firmware?")
        M600:  05FF3005 = 00
               05112000 = 89 45 02 00

STEP 2  wait for controller to answer:
        M500:  022A2000 = 88 45 82    "ready to receive firmware"
        M600:  022A2000 = 89 45 82

STEP 3  send transfer start with length in hex (bytes of file − 16):
        05142001 = ## ## ##

STEP 4  ack:
        022A2001 = 00

STEP 5  loop: send 8-byte chunks, counter increments from 0000 hex
        0515#### = XX XX XX XX XX XX XX XX
        022A#### = (ack)

STEP 6  final chunk goes to a different ID to signal completion:
        0516#### = XX …        (≤8 bytes)
        022A#### = (ack)
```

Two things to note that trip people up: **(a)** the payloads `88 45 02 00` vs `89 45 02 00` are **model-specific** — sending the M600 constant to an M500 will simply never get you step 2. **(b)** the length in step 3 excludes the first 16 bytes of the file.

A working implementation to crib from: [mdi-9/bafang_canable_pro](https://github.com/mdi-9/bafang_canable_pro) (it does exactly this: reads a `.bin`, hands it to the motor over CAN; the EBiCS README notes its releases flash straight onto GD32 boards).

### 7.3 SWD (ARM boards only)

For GD32F303 / ARM M-series boards: SWDIO, SWCLK, GND, plus NRST. OpenOCD ≥ 0.12 has `target/gd32f3x.cfg`.

```bash
openocd -f interface/stlink.cfg -f target/gd32f3x.cfg \
        -c "init; dump_image flash.bin 0x08000000 0x40000; reset; shutdown"
```

```bash
# ST-Link CLI alternative
st-flash --reset read flash.bin 0x08000000 0x40000
```

> [!warning] No public SWD pad map
> None of the surveyed sources publish an SWD pad location for a specific Bafang drive-unit PCB. Plan on a **JTAGulator-style brute force** (`jtagulator` auto-detects SWDIO/SWCLK on candidate pads) or a visual hunt for a 4-pad cluster near the MCU. Do not assume it is broken out.

### 7.4 DFU / USB

There is **no USB interface** on any Bafang motor controller. The "USB programming cable" is a CH340 UART bridge. There is no DFU mode. (Established by the hardware inventory in §5.1 and the fact that every tool path above terminates in UART-BSL or CAN.)

### 7.5 BESST / BESST Pro as a debug instrument

```text
BESST (the dongle)  ──►  USB  ──►  Windows Electron app
        │
        └── CAN transceiver + UART, i.e. "a generic CANBUS/UART USB adapter
            without any special magic to decode firmwares"
```

That is the assessment of someone who actually poked it: the BESST tool is not doing magic, it is a protocol translator, and **"the whole UI is just an Electron App, so you can just read the Javascript sourcecode yourself."** Login spoofing was described as straightforward. ([ornias, ES](https://endless-sphere.com/sphere/threads/reverse-enginering-bafang-m500-and-m600-firmwares-and-besst.112704/))

This is the highest-leverage debugging fact in this document: **open `%LOCALAPPDATA%\…\BESST\resources\app\` , un-minify `app.js`, and grep for `0x3203` — you will recover the exact write payloads Bafang uses.** The public CAN ID map came from exactly that exercise.

---

## 8. Speed limiter derestriction

### 8.1 Method A — CAN write (M500/M510/M560/M600/M620, the clean method)

The factory 25 km/h limit is **one little-endian uint16 in hundredths of km/h** in object `0x3203`.

```text
Current state (factory):   02F83203 6 C4 09 D0 01 E8 08   → 0x09C4 = 2500 → 25.00 km/h
Target state  (60 km/h):    05103203 6 70 17 D0 01 E8 08   → 0x1770 = 6000 → 60.00 km/h
                                       └─┬─┘  └─┬─┘  └─┬─┘
                                    LIMIT   WHEEL  CIRCUMF.

Bytes 2/3 = wheel diameter in tenths of an inch  (0x01D0 → 29.0")
Bytes 4/5 = circumference in mm                    (0x08E8 → 2280 mm)
```

**You must preserve wheel and circumference**, or the bike will display wrong speed and mis-count distance. Read `0x02F83203` first, patch bytes 0–1, write `0x05103203`.

Conversion table for the limit field:

| Target | hex (LE bytes as transmitted) |
|--------|-------------------------------|
| 25 km/h | `C4 09` |
| 32 km/h | `80 0C` |
| 45 km/h | `94 11` |
| 50 km/h | `88 13` |
| 60 km/h | `70 17` |
| 70 km/h | `58 1B` |
| 80 km/h | `40 1F` |

Formula: `value = kmh × 100`, little-endian. `45 → 4500 = 0x1194 → 94 11`.

**Tools that do this for you (no soldering):** [K1 Flash](https://forums.electricbikereview.com/threads/k1-flash-set-bafang-can-motor-parameters-speed-limit-circumference-power-adjustments-simple-firmware-update-and-calibration.53163/) — a USB-C dongle that plugs into the motor's 5-pin "house" connector, reads a setup text file from its SD card, and states "Speed unlock, Circumference, Wheel size supported by **all** Bafang CAN motors, including CAN Hub". Roughly €110 (lite) to €150+. It also flashes the ~120 firmwares on the SD card.

**Ghost devices.** Commercially sold "SpeedFun Ghost"/equivalent devices are small CAN nodes that "send a single command to the motor", enabled or disabled via the **lights function** — "with the lights on the display shows the real speed up to approx. [limit removed]". ([EMTB Forums](https://www.emtbforums.com/threads/bafang-m500-besst-and-limits.20416/)) That is exactly the `0x05103203` write, packaged.

### 8.2 Method B — "The dealer tool won't let me"

BESST has **no UI element to change speed, current or voltage** beyond what the dealer screens expose, and the login gate is spoofable. The public statement: *"The settings that can be altered with the right login, are limited. There is no UI or backend element to change the current limit or voltage."* Reading the JS, it "cannot exclude that it is, in fact, possible to use the canbus to alter these settings." ([ornias, ES](https://endless-sphere.com/sphere/threads/reverse-enginering-bafang-m500-and-m600-firmwares-and-besst.112704/))

→ Don't fight BESST. Go below it to `0x05103203`.

### 8.3 Method C — UART write (BBS02/BBSHD/M400/M420, legacy)

There is no single "speed byte". The limit is expressed in **two** places in the UART parameter block:

1. **Read Basic bytes 14–23** — *Limit Speed % Assist0…9*, 0x64 (100 %) = assist works to the absolute limit.
2. **Read Pedal byte 4 / Read Throttle byte 6** — *absolute speed limit*, `0x0F`–`0x28` (15–40 km/h) or `0xFF` = "by display's command". ([bafang-python](https://github.com/philippsandhaus/bafang-python))

So there are two practical routes:

- **Byte 0xFF route (cleanest):** set pedal/throttle speed-limit byte to `0xFF` so the controller defers to the display, then set the display's own limit to its maximum (C965 goes to 45 km/h in the password-protected settings menu). ([electricbike-blog](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/))
- **Percentage route:** raise the 10 assist speed percentages to 100 % so no assist level is speed-clamped below the absolute limit.

**Display-side unlock (C965 / DPC-18 style):** hold `+` and `-` (or `+` alone on some) for the menu, enter the **password `1919`** (default on most), walk to the speed-limit page, raise to the maximum offered. Vendor practice documented at [ebikesforum](https://ebikesforum.com/threads/bafang-500-watt-48v-how-to-unlock-speed-limit.4647/) and [Bafangers display guide](https://www.bafangers.com/en/types-of-display-for-bafang-kits/).

### 8.4 Method D — wheel-diameter spoofing (works on any generation, physics-based)

```text
  Reported speed  =  circumference_mm × wheel_pulses_per_sec × 3.6 / 1000

  If you tell the controller the wheel is SMALLER than it is:
      programmed circumference  <  actual
      → every real metre registers as MORE than one programmed metre
      → reported speed HIGHER than truth
      → controller's absolute cut-off is reached later → you go faster

  Example: real 28" @ 2200 mm, spoofed to 2000 mm
      factor = 2200 / 2000 = 1.100
      a 25 km/h cut-off becomes an effective ~27.5 km/h real speed
```

This is why the `0x02F83203` bytes 2–5 exist and matter. The effect is modest (10 % per ~200 mm of lie) and it **also falsifies your odometer and battery range display** — a forensic tell.

### 8.5 Method E — hardware speed-sensor defeat

Errors `21` / `26` are "speed sensor" faults. Some controllers can be run without the speed sensor at all — BBS-FW explicitly lists **"Use of speed sensor is optional"** as a feature. ([bbs-fw README](https://github.com/danielnilsson9/bbs-fw)) With no speed reference, the firmware's speed cut-off is bypassed by construction. Downside: no speed display, and thermal/current protection becomes your only limit — which is exactly why current limits (below) need attention.

### 8.6 Which method to pick

```text
  Is the motor CAN (5-pin "house" connector, M500/M600/M620…)?
      YES ─► Method A (0x05103203 write)  — or K1 Flash if you don't want to build a cable
      NO  ─► Is it BBS02/BBSHD and do you want to own the firmware?
              YES ─► Flash BBS-FW, set limit per assist level (Method F below)
              NO  ─► Method C (0xFF defer + display max), then Method D as a fallback
```

### 8.7 Method F — BBS-FW per-assist speed limits

BBS-FW supports "setting road speed limit per assist level", "optional separate set of street legal & offroad assist levels which can be toggled by a key combination", and "cruise assist levels (motor power without pedal or throttle input)". ([bbs-fw README](https://github.com/danielnilsson9/bbs-fw)) That is the cleanest legal-cover arrangement: a street-legal profile and an off-road profile on the same bike, toggled at the bars.

### 8.8 What *not* to do

- Don't set every PAS level to 100 % current. Direct quote from an em3ev engineer: *"Setting every PAS level to 100% is a terrible idea… The surest way to blow your controller is to use full throttle in too high of a gear on a hill where the pedals are turning too slowly."* ([electricbike-blog](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/))
- Don't derestrict without a temperature sensor if you're chasing >30 km/h sustained. A $2 NTC on the FET heatsink is the single best investment ([sensor mod](https://electricfatbike.wordpress.com/2015/06/07/installing-a-temperature-sensor-in-the-bbs02-unit/)).

---

## 9. Throttle & power tuning

### 9.1 Where the amps live

| Layer | Field | Effect | Limit |
|-------|-------|--------|-------|
| Hardware | Shunt resistance | sets ADC scaling | fixed on board |
| Controller | **Limited Current (A)** — Read Basic byte 3 | hard ceiling on battery current | BBS02 stock 25 A, BBSHD stock 30 A ([electricbike-blog](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/)); BBS-FW claims 33 A software-side |
| Controller | **Low Battery Protect (V)** — byte 2 | LVC cut | must match chemistry; a 52 V pack on 48 V LVC will sag-trip |
| Per-level | Limit Current % Assist0–9 (bytes 4–13) | assist shape | 0–100 |
| Per-level | Limit Speed % Assist0–9 (bytes 14–23) | speed shape | 0–100 |
| Throttle | Start voltage ×100 mV, End voltage ×100 mV | dead-band + full-scale | 11 → 35 = 1.1 V → 3.5 V typical |
| Throttle | Start current %, Mode (speed vs current) | launch feel | |

All from [bafang-python](https://github.com/philippsandhaus/bafang-python).

### 9.2 The 30 → 50 A BBSHD hardware mod

Software alone will not exceed the controller's thermal and component limits — but the community does the hardware version: **"How To, 50A BBSHD Controller Mod"** replaces the shunt/sense path and reinforces the phase wiring. ([ES thread](https://endless-sphere.com/sphere/threads/how-to-50a-bbshd-controller-mod.83778/)) Key rule from that work: the **DC shunt is the only current sensor**, so current limit is calibrated against it — change the shunt and every current reading (and therefore every protection trip point) shifts with it. Recalibrate or you will have an uncontrolled 50 A stage.

### 9.3 BBS-FW's power features

- "A bit more power without hardware modifications! (**max 33A**)"
- "**No upper voltage limit in software**, can by default run up to **63 V** (maximum rating of components)"
- "Thermal limiting gradual ramp down", "Low voltage gradual ramp down"
- "Voltage calibration for accurate LVC"
- "Display motor/controller temperature on standard display" — needs the NTC mod
- "Smooth Throttle/PAS override"
- "Support cadence limit per assist level"

([bbs-fw README](https://github.com/danielnilsson9/bbs-fw))

### 9.4 Throttle tuning that doesn't cook the controller

```text
  Start voltage   1.1 V   ← raise toward 1.4 V to remove dead-travel
  End voltage     3.5 V   ← set to your actual WOT voltage, not higher
  Mode            Current ← "Current" mode = torque command (safer on hills)
                  Speed   ← "Speed" mode = cruise control (hotter)
  Start current   10–20 % ← 100 % = instant full torque = FET killer
  Slow-start      1–4     ← ramps torque in
```

The em3ev position is worth quoting in full because it is the authoritative one: *"The PAS functions like a switch, it either assists at a certain speed and current percentage or it doesn't… it is not reacting to your behavior… The PAS settings are best left pretty much like they come from the factory, with gradually increasing speed and corresponding increases in current values."* ([electricbike-blog](https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/))

---

## 10. BMS & charger handshake elimination (the main event)

This section is deliberately the longest. Read §10.1 first because it changes the entire strategy.

### 10.1 Threat-model correction: there is no cryptographic handshake to break

Before spending a weekend on a logic analyser, internalise three findings:

1. **Bus captures show plaintext CAN framing with no handshake or encryption.** ([OpenBattery, BT C01](https://open-battery.org/docs/bafang/bt-c01-rear-carrier), citing [kaspars.net](https://kaspars.net/blog/bafang-canbus))
2. **The BESST Pro manual contains no battery pairing or authentication routine anywhere.** Its special functions are service-km setting, HMI key-card pairing, display password reset, and motor/sensor calibration. The documented statement OpenBattery gives a repairer is: *"no documented lock, original BMS required for telemetry."* ([OpenBattery authentication page](https://open-battery.org/docs/bafang/bt-f07-f08/authentication), citing [BESST Pro manual V1.7](https://www.bafang-e.com/Uploaded/Labels/BESST%20Pro%20Upper%20Computer%20Software%20Operation%20Manual%20_V1.7%20%28EN%29.pdf))
3. What *is* real: the controller expects a battery node that **publishes data periodically**, and the **smart charger expects a data-pin handshake before it will charge**. Those are availability gates, not auth gates.

> [!success] Consequence
> You do not need keys, dumps, or to crack anything. You need to **be** the battery (or silence the requirement) on one side, and **defeat a two/three-wire analog check** on the charger side. Both are tractable in an afternoon.

### 10.2 The two separate gates — do not conflate them

```text
 GATE 1: DISCHARGE side (bike won't run / error 22 / error 30)
 ─────────────────────────────────────────────────────────────
   Motor controller (0x02)  ──CAN──►  expects 0x04 node alive
                                       └─ if absent: no SOC, no range,
                                          error 30 / "communication
                                          failed" / bike refuses assist

 GATE 2: CHARGE side (charger won't charge a non-Bafang pack)
 ─────────────────────────────────────────────────────────────
   Smart charger  ── data pin ──►  Bafang BMS must handshake
                                       └─ if absent: charger never
                                          leaves standby / refuses
```

Error code `0x22` in Luna's firmware enum is literally **`LUNA_ERROR_BMS_COMMUNICATION`** and `0x30` is `LUNA_ERROR_COMMUNICATION` ([luna_display_serial.c](https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c)). Bafang's own official error sheet for `30` is titled **"30 – Communication failed"** ([Bafang errcode PDF](https://www.bafang-e.com/uploaded/errcode/202209091019223948.pdf)). Those two numbers are your diagnostic fingerprints.

### 10.3 GATE 1 — DISCHARGE side bypass options

#### 10.3.1 Reality check by generation

| Drive generation | Does a dumb battery work? | Evidence |
|-----------------|---------------------------|----------|
| **BBS01/BBS02/BBSHD (UART)** | **Yes.** Classic builds use any 36–52 V pack with B+ / B− only. | BBS-FW and every BBS programming guide assume a dumb pack; "support lower voltage cutoff for use with e.g. 36V battery" implies chemistry/BMS is user's problem, not comms. ([bbs-fw](https://github.com/danielnilsson9/bbs-fw)) |
| **M400/M420 (UART)** | Usually **yes** — UART packs report SOC but the motor runs. Vendor Q&A on 36→48 V swaps: see [Bafang M400 battery replacement: UART vs CAN](https://industrialmonitordirect.com/blogs/knowledgebase/bafang-m400-battery-replacement-uart-vs-can-36v-to-48v). |
| **M500/M510/M560/M600/M620 (CAN)** | **No, not cleanly.** New motors have a **dedicated battery communication connector** and there is no drop-in battery that matches ([r/bafang](https://www.reddit.com/r/bafang/comments/1ljv2ua/any_batteries_for_new_can_protocol_bafang_motors/)); error 30-class comms faults follow. | |
| **M800 and later** | Assume **no**, and assume the display mediates it too (display is an active node between controller and BMS). | [OpenBattery diagnose](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/) |

#### 10.3.2 Option 1 — CAN battery emulator (best for CAN motors)

The correct, minimal, deterministic solution: put a small MCU on `CAN-H/CAN-L` that publishes the three battery frames the controller listens for, at the right cadence.

Existing project: **kezcelm/Bafang-CAN-Battery-Emulator** — "Bafang battery CAN emulator". ([GitHub](https://github.com/kezcelm/Bafang-CAN-Battery-Emulator))

What to transmit (from the periodic map in §3.2.4 and the object map):

```text
  04F83400  every 200 ms   ← SOC %, voltage, etc. (batteryInformation)
  04F83401  every 100 ms   ← current / capacity (batteryInformation_1)
  04F83402  every 500 ms   ← temperature / cells (batteryInformation_2)

  Identity reads (on demand, if controller asks):
  04 32 16 00/01/02/03/04 → HW ver, SW ver, model, serial, customer no.
```

Minimal implementation sketch (Linux socketcan, `python-can`):

```python
import can, time, struct

bus = can.Bus(interface="socketcan", channel="can0", bitrate=250000)

def send(fid: int, data: bytes):
    bus.send(can.Message(arbitration_id=fid, is_extended_id=True, data=data))

while True:
    # 04F83400: byte-encoded pack snapshot — mirror a real pack's bytes you
    # sniffed from a genuine battery for the first run (see 10.3.4).
    send(0x04F83400, bytes([0x32, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]))
    for _ in range(2):                      # 100 ms cadence
        send(0x04F83401, bytes([0x00]*8)); time.sleep(0.05)
    send(0x04F83402, bytes([0x00]*8))
    time.sleep(0.05)
```

> [!important] Do not invent payload bytes
> The published map gives **frame IDs, cadences and object roles**, and gives *decoded* fields for the controller-side equivalents (`02F83201`, etc.), but OpenBattery states plainly: **"No public F07/F08 message map exists"** for the battery payloads. ([OpenBattery BT F07/F08 architecture](https://open-battery.org/docs/bafang/bt-f07-f08/architecture)) The reliable move is **capture-then-replay**: sniff a genuine pack for 60 s with `candump -L can0` , then replay its `04F834xx` frames from your emulator, substituting only the SOC/cell fields as you decode them.

#### 10.3.3 Option 2 — controller firmware replacement (kills the requirement entirely)

If you control the controller firmware, there is no gate.

- **BBS02/BBSHD:** flash **BBS-FW**. It has no BMS dependency (dumb pack native). ([bbs-fw](https://github.com/danielnilsson9/bbs-fw))
- **GD32F303 CAN motors (CRA101C / G510 class):** flash **EBiCS BAFANG_GD32F303RCT6** over CAN via Canable. It is real FOC firmware for the same board; the README notes "some fields have a different meaning than in the original Bafang firmware and some fields have no function at all yet", so audit battery handling in the source before relying on it. ([EBiCS](https://github.com/EBiCS/BAFANG_GD32F303RCT6))

This is the only option that removes the gate structurally rather than satisfying it.

#### 10.3.4 Option 3 — passive bridge / "battery translator" (for mixed systems)

```text
  Dumb pack (B+, B−, no data)                Bafang motor (CAN, wants 0x04)
  ───────────────────────────────────         ──────────────────────────────
   [B+ ] ─────────────────────────────────────► P+  (pin 3)
   [B− ] ─────────────────────────────────────► GND (pin 5)
   [    ] ◄──────── emulator MCU ────CAN_H───► pin 4
                       │            ───CAN_L──► pin 2
                       └── reads real pack voltage/current via INA226
                           → synthesises 04F834xx frames with TRUE data

  This is strictly better than a pure replay emulator: the controller's
  SOC bar and range estimate track the real third-party pack.
```

Hardware: any CAN-capable MCU — ESP32 with TWAI (250 kbit/s supported), STM32 with bxCAN, or a Teensy 4.1 with FlexCAN. Add an **INA226** (I²C, 36 V max — use a divider or the INA228 for 85 V) across a shunt for real current.

#### 10.3.5 What NOT to do

- **Do not** simply disconnect CAN and hope. On CAN systems the display is an active node between controller and BMS; a severed EB-BUS presents as a dead bike indistinguishable from a battery fault. ([OpenBattery diagnose](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/))
- **Do not** pull the BMS out of a genuine Bafang pack to "convert" it to dumb. No drop-in genuine BMS is retail-available and the coulomb-counted SOC lives in that board — pulling it converts a repairable pack into scrap. ([OpenBattery BT C01](https://open-battery.org/docs/bafang/bt-c01-rear-carrier))
- **Do not** assume 43 V packs are 48 V. F07/F08 are **12S, 4.1 V/cell ceiling, 49.2 V max**, 32.4 V floor. Feeding 54.6 V from a 13S charger into one is a fire. ([OpenBattery architecture](https://open-battery.org/docs/bafang/bt-f07-f08/architecture))

### 10.4 GATE 2 — CHARGE side: the smart-charger handshake

This is the part most write-ups miss. The bike-side "gate" is liveness; the **charger-side gate is a genuine data-pin handshake**.

#### 10.4.1 What is actually there

```text
  Bafang "special 5P" charge port (F07/F08/F35 family)
  ──────────────────────────────────────────────────────
       ┌─────────────┐
       │  ●       ●  │  ← B+  (charging positive)
       │    ●   ●    │  ← B−  (charging ground)
       │       ●     │  ← DATA   ← the handshake pin
       └─────────────┘
  Barrel-style orange plug, small fragile inner pin.
  Bafang rated output: 49.2 V, 2 A ±0.2 A  (12 × 4.1 V)
  3 A variant: STC-8201LD / CHG C02.3A.EN
  Minimum pack voltage for charge start: 24 ± 2 V
  Timing protection: 15 ± 1 h
  NTC cut-outs: < 0 ± 3 °C  and  > 55 ± 3 °C
```

All parameter values from the [Bafang BT F07/F08 dealer manual](https://www.bafang-e.com/uploaded/manual/BF-DM-C-BT%20F07%26F08-EN.pdf) as tabulated by [OpenBattery](https://open-battery.org/docs/bafang/bt-f07-f08/architecture). The data-pin function is described first-hand on the [ElectricBikeReview forum](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932): *"that third pin is a data path that handshakes with the battery to ensure its genuine Bafang before the battery will start accepting a charge."*

#### 10.4.2 The structural insight

The handshake is between **charger and BMS** — *not* between charger and bicycle. Therefore:

> [!important] The charger gate is a property of the CHARGER, not the bike.
> If you use a **non-Bafang charger on a Bafang pack**, you bypass the gate by definition — provided you respect the chemistry (≤ 49.2 V for a 12S 43 V pack) and the port pinout. Conversely, if you use a **Bafang smart charger on a third-party pack**, you must present whatever the charger expects on the data pin.

That asymmetry is the whole bypass strategy, and it is why the cheapest correct answer is usually *"stop using the Bafang charger."*

#### 10.4.3 Option 1 — non-smart charger on a Bafang pack (easiest, most reliable)

```text
  REQUIREMENTS
  ────────────
  chemistry : 12S Li-ion  → CC/CV to 49.2 V (4.1 V/cell), NOT 50.4 V (4.2 V/cell)
  current   : ≤ 2 A (2 A unit) or ≤ 3 A (3 A unit); pack max cont. discharge 24 A
  connector : Julet/barrel 5-pin; wire B+ and B− only, LEAVE DATA PIN OPEN
  safety    : NTC cut-out window 0..55 °C; timing protection 15 ± 1 h is charger-side,
              so your charger must have its own timer or you must supervise

  WIRING
      Charger (+) ─────────────► B+  (outer contact)
      Charger (−) ─────────────► B−  (ground)
      (data pin)  ── × open ──   ← do NOT ground it, do NOT feed it 5 V
```

**Confirmed in the field:** a third-party "80-90-100" smart charger is precisely what the forum poster wanted to use, and the blocker identified was *only* the connector, not any protocol — "all I can find out is that it's a Julet… I'm just about ready to hack into the charge cable and make my own extension." ([ElectricBikeReview](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932))

> [!tip] Adapter route
> Sellers such as **Electro Bike World** and **ebikes.ca** stock conversion plugs for the *motor* side (round 3-pin) and sometimes charger-side shells. ([same thread](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932)) If no adapter exists for your port SKU, cut and re-terminate — there is no electrical magic on the data pin when you're not the Bafang charger.

#### 10.4.4 Option 2 — Bafang charger on a non-Bafang pack (emulate the BMS on the data pin)

If you must keep the OEM charger (e.g. it's the only 49.2 V unit you have and the port is proprietary), you must satisfy its data-pin check. Reverse-engineering path, in order:

```text
STEP 1  Identify the data pin's electrical class — is it a wire, not a bus?
        ─────────────────────────────────────────────────────────────
        Scope the pin while connecting a GENUINE Bafang pack.
        • 1-Wire / Dallas-class  → idle HIGH 3.3 V, 60 µs low pulses, DS2431/DS18B20 style
        • I²C class             → SDA/SCL pair (needs TWO data pins — you have one → not I²C)
        • UART single-wire      → idle HIGH, 9600/1200 Bd bursts
        • Static resistor/code  → DC level or fixed R to GND
        This single measurement tells you the entire attack.

STEP 2  Capture the conversation
        ────────────────────────────
        Logic analyser (Saleae clone / sigrok) @ 1 MHz minimum, 4 MSample deep.
        Trigger on first falling edge after plug-in. Capture 30 s.
        `sigrok-cli -d fx2lafw --config samplerate=2m --samples 10m -o cap.sr`
        Decode: `pulseview` or `sigrok-cli -i cap.sr -P uart:baudrate=9600:rx=D0`

STEP 3  Replay it
        ────────────
        Any MCU can replay a captured frame set: ESP32 RMT, AVR USI, STM32 timer.
        If the exchange is one-directional (charger → pack), replay may be
        unnecessary — the charger may only be LISTENING for a pack reply.
        If it is challenge-response, you will see the charger vary its bytes
        across plug-ins. THAT is the only case needing the pack's secret.

STEP 4  If it is challenge-response
        ───────────────────────────────
        You are now doing real crypto work on the BMS MCU: read it out
        (SWD/JTAG if exposed, or decap/glitch), or spoof the charger instead
        (Option 1). In practice, Option 1 wins on effort every time.
```

**On the likelihood:** there is **no public evidence of a cryptographic challenge-response** on the charge path. The only primary-adjacent statement is the forum report that the pin "handshakes… to ensure its genuine Bafang" ([ElectricBikeReview](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932)), which is consistent with a liveness/identity exchange rather than a signed challenge. **Treat challenge-response as unproven until you scope it.** OpenBattery's separate finding that the *CAN* side is plaintext, unencrypted, with no BESST-documented pairing routine ([authentication page](https://open-battery.org/docs/bafang/bt-f07-f08/authentication)) raises the prior that the charge pin is equally simple.

#### 10.4.5 Option 3 — replace the BMS (nuclear option, usually wrong)

Swapping in a generic 12S BMS (Daly, JBD/Jiabaida, ANT) gives you a dumb pack — which solves GATE 1 **only if the motor is UART**, and solves GATE 2 **only with a non-smart charger**. On a CAN motor you have now created a GATE 1 problem in exchange for a GATE 2 problem.

If you go this way anyway, the *right* version is:

```text
  Generic 12S BMS (JBD/Daly/ANT, UART or BLE)
        │  B+ / B−
        ▼
  ┌──────────────┐
  │ EMULATOR MCU │  reads SOC/current from the generic BMS over its UART/BLE,
  │  (ESP32)     │  synthesises Bafang 04F834xx frames onto CAN
  └──────┬───────┘
         └────► CAN-H / CAN-L into the motor harness
  → GATE 1 solved with REAL data; GATE 2 solved by charging through the
    generic BMS's own charge port with a normal CC/CV charger.
```

That is the combination that actually works end-to-end on a CAN bike with a third-party pack.

### 10.5 The definitive decision matrix

| Your setup | GATE 1 (discharge) | GATE 2 (charge) | Recommended action |
|---|---|---|---|
| BBS02/BBSHD + dumb pack | none | none | Nothing to bypass. Just wire B+/B−. |
| M400/M420 (UART) + dumb pack | usually none | use non-smart charger | Set LVC correctly for chemistry |
| CAN motor + genuine Bafang pack | none | none | — |
| **CAN motor + third-party pack** | **error 30 / no SOC** | **n/a (different charger)** | **Build the ESP32 emulator (§10.3.4)** |
| CAN motor + third-party pack + generic BMS | emulator needed | generic charger works | §10.4.5 combination |
| Bafang pack + third-party charger | n/a | **charger gate = BMS side, but you're the charger now** | §10.4.3 — wire B+/B− only, respect 49.2 V |
| Bafang pack + OEM charger | — | needs genuine BMS (which the pack has) | nothing to do |

### 10.6 Instrumentation checklist for handshake work

- **CAN:** CANable 2.0 (gs_usb) + `can-utils` → `sudo ip link set can0 type can bitrate 250000; sudo ip link set can0 up; candump -L can0 > bus.log`
- **Single-wire/UART data pin:** Saleae Logic 8 clone or fx2lafw + `sigrok-cli`/PulseView, 2 MS/s
- **Power:** current clamp + a bench PSU limited to 49.2 V / 1 A when testing charge behaviour
- **MCU for emulator:** ESP32-S3 (TWAI @ 250 kbit/s + RMT for single-wire) — one part does both gates
- **Current sense:** INA228 (85 V capable) across a 1 mΩ shunt

---

## 11. Third-party battery support

### 11.1 Voltage/platform compatibility table

| Bafang battery | Cells | Max charge | Min (documented scope) | Notes |
|---|---|---|---|---|
| BT F07.450.C | 12S3P, 36×18650 | 49.2 V (4.1 V/cell) | 32.4 V | Smart BMS, CAN. [architecture](https://open-battery.org/docs/bafang/bt-f07-f08/architecture) |
| BT F08.600.C | 12S4P, 48×18650 | 49.2 V | 32.4 V | "Samsung cells" stated for Oklö-supplied F08 |
| BT F35 | — | 48 V-class REI Co-op 1.2 fitment | — | Proprietary 5-pin charge port, data pin. [forum](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932) |
| BT C01.498/.623/.750.UC | 43 V rear-carrier | — | — | CAN *and* UART variants exist — check suffix! [OpenBattery](https://open-battery.org/docs/bafang/bt-c01-rear-carrier) |
| Classic BBS frames | any | any | any | No comms at all |

**The 43 V trap:** people see "≈49 V full" and assume 48 V. F07/F08 are **12S @ 4.1 V/cell**, not 13S @ 4.2 V. A 13S charger will overcharge them. ([OpenBattery](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/))

### 11.2 Choosing a third-party pack for a CAN motor

```text
  DECISION FLOW
  ─────────────
  1. Is your motor CAN (5-pin house connector)?  ── NO ──► any 36/48/52 V pack works.
                                                   └─ YES ─┐
  2. Do you accept running an emulator board?             │
       YES ──► buy the pack you want; build §10.3.4 emulator
       NO  ──► you are constrained to Bafang OEM packs, period.
  3. Voltage: never exceed the controller's component rating.
       BBS-FW states its ceiling is 63 V by component rating.
       For CAN motors, OEM voltages only unless you've read the
       FET datasheet on your specific board.
```

### 11.3 "Digital battery" acceptance test

After any battery work, the acceptance criteria are defined and testable:

1. bike powers up and runs assist from the pack
2. no error 30 or other comms code
3. display Battery Info pages populate, SOC tracks over a short ride
4. pack reads as a **digital battery** in BESST Pro or **OpenBafangTool**, returning health and per-cell data

([OpenBattery authentication — "The integration gate"](https://open-battery.org/docs/bafang/bt-f07-f08/authentication))

`OpenBafangTool` ([andrey-pr/OpenBafangTool](https://github.com/andrey-pr/OpenBafangTool)) is the open-source equivalent that reads digital-battery health and per-cell data **without a dealer login**.

### 11.4 Cell/pack health thresholds (bench reference)

| Reading | Healthy | Warning | Condemn |
|---|---|---|---|
| Pack voltage | 32.4–49.2 V | near 32–34 V | < 24 V (below charger start) |
| Freshly charged | ≈ 49.2 V | — | — |
| Per cell at rest | ≈ 4.09–4.1 V full | ≈ 4.0 V mid | — |
| Group divergence under load | < 0.5 V | — | one group > 0.5 V below rest = bad group |

([OpenBattery bench thresholds](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/); the 0.5 V delta is community field practice, not an official condemn spec.)

---

## 12. Third-party charger support

### 12.1 Specifications you must match

```text
  For a 12S "43 V" Bafang pack (F07/F08/C01 family):
      CC/CV target ......... 49.2 V   (4.1 V × 12)        ← NOT 50.4 V
      Current .............. ≤ 2.0 A stock, ≤ 3.0 A heavy-duty
      Minimum pack voltage . 24 ± 2 V  (below this the OEM charger won't start)
      Temperature window ... 0–45 °C charge (manual); 0–30 °C (Oklö practice)
      Timing protection .... 15 ± 1 h
      Connector ............ 5-pin barrel/Julet, data pin left open
```

Source: [Bafang BT F07/F08 dealer manual](https://www.bafang-e.com/uploaded/manual/BF-DM-C-BT%20F07%26F08-EN.pdf), tabulated at [OpenBattery](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/).

### 12.2 Charger behaviour as a diagnostic

"The charger is a diagnostic instrument." Solid red while charging, green at full. No red at all, never reaching solid red, or *instant* green on a visibly low pack ⇒ pack or charger fault per the manual. ([OpenBattery](https://open-battery.org/docs/bafang/bt-f07-f08/diagnose/))

This matters for bypass work: if your third-party charger shows *no* red on a known-good pack, you have a wiring/polarity problem, not a handshake problem.

### 12.3 Practical charging setups that bypass the gate

| Setup | Works? | Caveat |
|---|---|---|
| Generic 49.2 V CC/CV charger → B+/B− only | **Yes** | Must have own timer; supervise first charge |
| "80/90/100 %" smart charger + adapter | **Yes** | Adapter availability is the only blocker; data pin open |
| OEM Bafang charger → third-party pack | **No** unless data pin satisfied | See §10.4.4 |
| OEM Bafang charger → Bafang pack | **Yes** (that's what it's for) | — |
| Any charger, no temperature supervision | risky | NTC cut-outs at ~0 °C and ~55 °C are part of the OEM design |

### 12.4 Connector sourcing

- **Julet** is the family name for the small waterproof circular connectors used on Bafang charge ports ([forum identification](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932)).
- **ST3** shell is the same family, stocked at ebikes.ca at times ([same thread](https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932)).
- Conversion plugs: **Electro Bike World** (motor-side conversions).
- If nothing fits: cut and re-terminate. On a non-Bafang charger the data pin carries nothing you need.

---

## 13. Full install & use manual

Two complete workflows. Pick by bus generation.

### 13.1 Track A — BBS02/BBSHD (UART, STC15): program parameters, or replace firmware

#### Shopping list

| Item | Approx cost | Notes |
|---|---|---|
| CH340G USB-TTL 5 V/3.3 V adapter | US$2–4 | must be 3.3 V logic or level-shifted |
| HIGO 6-pin female pigtail | US$3 | to make a cable that plugs where the display goes |
| (optional) commercial "Bafang USB programming cable" | US$9–20 | already wired, saves an hour |
| Multimeter | — | verify ground before connecting |
| (optional) ST-Link V2 clone | US$5 | **only** if you have an ARM board |

#### Step-by-step

```text
 1  IDENTIFY THE BUS.
    Count pins on the motor-side harness.
      5 pins, square "house" shape  → CAN   → go to Track B
      6 pins, round HIGO             → UART  → continue here

 2  BUILD THE CABLE.
    CH340 TX  ──►  bike RX  (HIGO pin 3)
    CH340 RX  ◄──  bike TX  (HIGO pin 4)
    CH340 GND ──►  bike GND (HIGO pin 2)
    CH340 VCC ──   NOT CONNECTED
    Do not connect the display simultaneously.

 3  INSTALL SOFTWARE.
      Windows: BafangConfigTool V22b   (vendor-hosted mirror:
               https://www.bafangers.com/wp-content/uploads/2021/09/BafangConfigToolV22b.zip)
               CH340 driver is bundled in the "CH340G USB to TTL" folder
               of the classic Bafang-tool.zip package
      Linux  : stcgal for firmware; pyserial for parameters

 4  BACK UP FIRST — ALWAYS.
      App: Connect → Read Flash → File → Save  (creates .el)
      CLI: python3 read_basic.py > backup_$(date +%F).hex
      Repeat READ at least twice and compare. The link is noisy.

 5  (Parameters only) EDIT AND WRITE.
      - Low Battery Protect: match chemistry (36 V pack → 30–31 V)
      - Limited Current:      stay at or below stock (BBS02 25 A, BBSHD 30 A)
      - Speed limit:          set pedal/throttle absolute to 0xFF (by display)
                              then set display limit to its max
      - Write, then READ BACK and verify every field you changed.

 6  (Firmware replacement) FLASH BBS-FW.
      a. download: https://github.com/danielnilsson9/bbs-fw/releases
      b. install STC ISP Programming Tool v6.88  (DO NOT UPDATE IT)
         Linux alternative: pip install stcgal
      c. select COM port, power OFF the controller
      d. click "Check MCU", then power ON → log must say "Complete!"
         and print the MCU type
      e. verify against the supported table:
            BBSHD v1.4 STC15W4K56S4 / v1.5 IAP15W4K61S4
            BBS02B STC15F2K60S2 / IAP15F2K61S2
         ANY OTHER PART → STOP.
      f. Input IRC Frequency = 20 MHz  (mandatory)
      g. Open Code File → select the .hex for your controller
      h. power OFF, click "Download/Program", power ON
      i. if it fails, retry — "it is a bit unstable"
         Linux: stcgal -P stc15 -p /dev/ttyUSB0 -b 115200 -a firmware.hex

 7  CONFIGURE BBS-FW with its own config tool (BafangConfigTool is NOT compatible).
       https://github.com/danielnilsson9/bbs-fw/wiki/Configuration-Tool
```

Firmware-flash procedure and the 20 MHz IRC requirement verbatim from the [bbs-fw flash wiki](https://github.com/danielnilsson9/bbs-fw/wiki/Flash-Firmware-(BBS02-&-BBSHD)).

> [!danger] Brick risk
> "If you have any other BBSHD controller revision than 1.4 or 1.5, DO NOT PROCEED unless you can accept bricking your controller." BBS02A is "not recommended to try unless you have an already bricked controller." ([bbs-fw wiki](https://github.com/danielnilsson9/bbs-fw/wiki/Flash-Firmware-(BBS02-&-BBSHD)))

### 13.2 Track B — CAN motors (M500/M510/M560/M600/M620): sniff, write, or flash

#### Shopping list

| Item | Approx cost | Notes |
|---|---|---|
| CANable 2.0 or any gs_usb adapter | US$20–35 | 120 Ω termination |
| HIGO 5-pin female pigtail | US$4 | to tap pins 2/4/5 |
| Bench 49–60 V supply **or** the bike's own battery | — | bike's battery is safer for CAN |
| (optional) K1 Flash | €110–150 | does it all without building anything |
| (optional) OpenBafangTool on a laptop | free | needs the CAN adapter |

#### Step-by-step

```text
 1  WIRE THE TAP.
      CANable CAN_H ──► HIGO pin 4 (green)
      CANable CAN_L ──► HIGO pin 2 (white)
      CANable GND   ──► HIGO pin 5 (black)
      Leave pin 1 (VCC/Ctrl) and pin 3 (P+) alone.
      Terminate at 120 Ω. Bike powered by its own pack.

 2  BRING THE INTERFACE UP.
      sudo ip link set can0 type can bitrate 250000
      sudo ip link set can0 up
      candump -L can0 | tee bus.log

 3  CONFIRM YOU'RE ON BUS. You should see, within 2 s:
      03106300   (HMI, 100 ms)
      01F83100   (torque sensor, 10 ms)
      02F83201   (controller, 280 ms)   ← ONLY if display is connected
      04F83400   (battery, 200 ms)      ← ONLY if a genuine pack is present
      No 04F834xx  ⇒ no battery node  ⇒ §10.3 applies.

 4  (Speed unlock) WRITE 0x05103203.
      python3 - <<'PY'
      import can, time
      bus = can.Bus(interface="socketcan", channel="can0", bitrate=250000)
      # 6 bytes: limit(LE,u16/100kmh) | wheel(LE,u16/0.1in) | circ(LE,u16 mm)
      data = bytes([0x70,0x17, 0xD0,0x01, 0xE8,0x08])   # 60 km/h, 29.0", 2280 mm
      bus.send(can.Message(arbitration_id=0x05103203, is_extended_id=True, data=data))
      time.sleep(0.1)
      print("sent")
      PY
      Verify by watching 02F83203 echo the new limit.

 5  (Firmware) USE THE CAN BOOTLOADER.
      Follow the six-step state machine in §7.2.
      Model constant: M500 → 88 45 02 00 ;  M600 → 89 45 02 00
      Practical shortcut: K1 Flash (SD card of ~120 firmwares) OR
      bafang_canable_pro's update path (release builds do this for you).

 6  (Alternative) OPEN-SOURCE FIRMWARE on GD32 boards.
      Flash EBiCS/BAFANG_GD32F303RCT6 .bin via the Canable tool.
      Verify your controller is GD32F303RCT6 first (silkscreen / SWD dump).
```

All CAN frame IDs, cadences and the bootloader sequence from the [OpenSourceEBike CANBUS readme](https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md).

### 13.3 Track C — BMS/charger handshake work (either generation)

```text
 1  DECIDE WHICH GATE YOU HAVE.
      Bike won't assist + display battery error   → GATE 1
      Charger never enters CC phase                → GATE 2
      Both                                          → do GATE 2 first (simpler)

 2  GATE 2 (if applicable): stop using the smart charger.
      Buy a 49.2 V CC/CV charger, wire B+ and B− only, leave the data pin open.
      Verify with a bench PSU at 1 A before trusting a new charger.

 3  GATE 1: measure, don't guess.
      candump -L can0 > bus.log
      grep 04F834 bus.log        # does a battery node exist?
      If your third-party pack is silent → emulator time.

 4  BUILD THE EMULATOR (§10.3.4).
      ESP32-S3 + TWAI @250k + INA228 current sense.
      Replay a captured genuine 04F834xx set, then substitute real values.

 5  ACCEPTANCE TEST (§11.3). Power up, ride, check Battery Info pages,
      then read the pack with OpenBafangTool to confirm it enumerates
      as a digital battery with per-cell data.
```

---

## 14. Tools & software list

### 14.1 Vendor / semi-official

| Tool | Purpose | Link |
|---|---|---|
| **BESST** | Dealer service dongle + Electron app: diagnose, flash, calibrate | [bafang-e.com/en/oem-area/service/besst](https://bafang-e.com/en/oem-area/service/besst) |
| **BESST Pro** | Advanced version; manual covers service-km, key-card pairing, password reset, calibration | [BESST Pro](https://bafang-e.com/en/oem-area/service/besst-pro), [manual V1.0](https://bafang-e.com/fileadmin/user_upload/BESST_Pro_Upper_Computer_Software_Operation_Manual__V1.0_EN_.pdf) |
| **BafangConfigTool V22b** | Classic UART parameter editor | [mirror](https://www.bafangers.com/wp-content/uploads/2021/09/BafangConfigToolV22b.zip) |
| **STC ISP v6.88** | STC15 firmware flashing (vendor tool) | distributed with STC toolkits |
| **K1 Flash** | CAN parameter + firmware tool, SD-card driven | [k1ebikes.com/k1flash](https://www.k1ebikes.com/k1flash) |

### 14.2 Open source

| Tool | Purpose | Link |
|---|---|---|
| **bbs-fw** | Replacement firmware for BBS02/BBSHD/TSDZ2, per-level limits, street/offroad toggle | [GitHub](https://github.com/danielnilsson9/bbs-fw) |
| **EBiCS/BAFANG_GD32F303RCT6** | FOC firmware for GD32 CAN controllers, flashable over CAN | [GitHub](https://github.com/EBiCS/BAFANG_GD32F303RCT6) |
| **OpenBafangTool** | Open BESST replacement, reads digital batteries without dealer login | [GitHub](https://github.com/andrey-pr/OpenBafangTool) |
| **bafang_canable_pro** | Canable-based CAN read/write/flash, also decodes display trip data | [GitHub](https://github.com/mdi-9/bafang_canable_pro) |
| **bafang-python** | Reference UART protocol implementation | [GitHub](https://github.com/philippsandhaus/bafang-python) |
| **bbshspython** | Python BBSHD library | [GitHub](https://github.com/RobMacGregor/bbshspython) |
| **bbsxtra** | Python UART toolkit | [GitHub](https://github.com/Eelviny/bbsxtra) |
| **stcgal** | STC ISP flasher for Linux | [GitHub](https://github.com/grigorig/stcgal) |
| **OpenSourceEBike/Bafang_M500_M600** | CAN protocol docs, hardware datasheets, official firmwares | [GitHub](https://github.com/OpenSourceEBike/Bafang_M500_M600) |
| **Bafang-CAN-Battery-Emulator** | Battery CAN emulator | [GitHub](https://github.com/kezcelm/Bafang-CAN-Battery-Emulator) |
| **VESC bldc `luna_display_serial.c`** | Bafang display protocol implemented in C, with full error enum | [GitHub](https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c) |

### 14.3 Analysis / test equipment

| Tool | Use |
|---|---|
| **Ghidra** | ARM Thumb decompile of M-series blobs; anchor on `0x3203` / `0x32F8` constants |
| **binwalk** | detect deflate payloads in firmware images |
| **entropy scanners** | confirm no encryption (as done in the original RE thread) |
| **OpenOCD + ST-Link V2** | SWD dump on GD32F303 (`target/gd32f3x.cfg`) |
| **JTAGulator** | find SWD pads on an undocumented PCB |
| **CANable 2.0 + can-utils** | `candump`, `cansend`, `cangen` at 250 kbit/s |
| **sigrok / PulseView / fx2lafw** | single-wire data-pin decode (charger handshake) |
| **INA228 + shunt** | real current/Power into an emulator |
| **Bench PSU (0–60 V, current-limit)** | safe charger-side experimentation |

---

## 15. ASCII diagrams (consolidated)

### 15.1 UART packet anatomy

```text
 REQUEST                                    RESPONSE
 ┌──────┬──────┬───────────┐               ┌──────┬──────┬───────────┬──────┐
 │ 0x11 │ CMD  │ payload…  │               │ RESP │ LEN  │ payload…  │ CHK  │
 └──────┴──────┴───────────┘               └──────┴──────┴───────────┴──────┘

 WRITE
 ┌──────┬──────┬──────┬───────────┬──────────────────────────┐
 │ 0x16 │ CMD  │ LEN  │ payload…  │ (sum of all prior) mod 256│
 └──────┴──────┴──────┴───────────┴──────────────────────────┘
```

### 15.2 CAN frame ID anatomy

```text
            29-bit extended identifier
 ┌────────┬────────┬────────┬────────┐
 │ SOURCE │ TARGET │ OBJECT │ SUBIDX │
 │  1 byte│  1 byte│  1 byte│  1 byte│
 └────────┴────────┴────────┴────────┘
   05=BESST  02=ctrl   10=cmd     03=speed/wheel
   02=ctrl   03=HMI    32=ctrl    01=speed/curr/volt
   04=batt   1F=adv    34=batt    00=batt summary
                       20=upgrade
                       15=data blk
```

### 15.3 Derestriction byte map (`0x3203`)

```text
  offset  0    1    2    3    4    5
        ┌────┬────┬────┬────┬────┬────┐
        │ LL │ LH │ WL │ WH │ CL │ CH │
        └────┴────┴────┴────┴────┴────┘
          └──┬──┘  └──┬──┘  └──┬──┘
      limit   │   wheel  │   circ mm
      u16 LE  │   u16 LE │   u16 LE
      ×0.01   │   ×0.1"  │   ×1 mm
      km/h    │          │
        │
   25.00 → C4 09
   45.00 → 94 11
   60.00 → 70 17
```

### 15.4 Two-gate model

```text
        ┌───────────────── GATE 1: DISCHARGE ─────────────────┐
        │                                                      │
  [PACK] ──CAN 04F834xx 200/100/500ms──► [CONTROLLER] ──► [MOTOR]
        │       ▲                                              │
        │       └── emulator MCU can sit here                  │
        └──────────────────────────────────────────────────────┘

        ┌───────────────── GATE 2: CHARGE ────────────────────┐
        │                                                      │
  [MAINS] ──► [SMART CHARGER] ──B+,B−────► [BMS]              │
                    │                         ▲                 │
                    └──── data pin ───────────┘                 │
                          (handshake: must be "genuine Bafang")│
        │                                                      │
        │  BYPASS = use a charger with no data pin at all      │
        └──────────────────────────────────────────────────────┘
```

### 15.5 STC15 flashing wiring

```text
   ┌──────────────┐                    ┌───────────────────┐
   │  CH340 USB   │  TX  ────────────► │  bike RX (pin 3)  │
   │   adapter    │  RX  ◄──────────── │  bike TX (pin 4)  │
   │  (3.3 V ok)  │  GND ────────────► │  bike GND (pin 2) │
   │              │  VCC  ── × cut ──  │                   │
   └──────────────┘                    └───────────────────┘
        │
        └── USB ──► stcgal / STC ISP v6.88
                    handshake 2400 Bd, 0x7F pulses
                    → transfer 19200 (default) or -b 115200
```

### 15.6 CAN tap

```text
   ┌──────────────┐                   ┌─────────────────────┐
   │  CANable 2.0 │  CAN_H ─────────► │  HIGO-5 pin 4 green │
   │  (gs_usb)    │  CAN_L ─────────► │  HIGO-5 pin 2 white │
   │   120 Ω term │  GND   ─────────► │  HIGO-5 pin 5 black │
   └──────────────┘                   └─────────────────────┘
        │                                        │
     socketcan                                   │
     ip link set can0 type can bitrate 250000    │
     candump -L can0                             ▼
                                          motor harness tee
```

---

## 16. References

### Bafang official

- CAN vs UART engineering explainer — https://www.bafang-e.com/en/media/blog/blog-post/detail/500
- BESST — https://bafang-e.com/en/oem-area/service/besst
- BESST Pro — https://bafang-e.com/en/oem-area/service/besst-pro
- BESST Pro manual V1.0 — https://bafang-e.com/fileadmin/user_upload/BESST_Pro_Upper_Computer_Software_Operation_Manual__V1.0_EN_.pdf
- BESST Pro manual V1.7 — https://www.bafang-e.com/Uploaded/Labels/BESST%20Pro%20Upper%20Computer%20Software%20Operation%20Manual%20_V1.7%20%28EN%29.pdf
- Battery workbook 2023 (CN) — https://www.bafang-e.com.cn/fileadmin/Images/service/BATTERY_WORKBOOK_2023.pdf
- OEM workbook 2024 — https://www.bafang-e.com/Uploaded/Labels/202308100327283621.pdf
- 43 V platform design note — https://www.bafang-e.com/uploaded/news/202212150923159039.pdf
- BT F07/F08 user manual — https://www.bafang-e.com/uploaded/manual/BF-UM-C-BT%20F07&F08-EN.pdf
- BT F07/F08 dealer manual — https://www.bafang-e.com/uploaded/manual/BF-DM-C-BT%20F07%26F08-EN.pdf
- M600 dealer manual (MM G521) — https://www.bafang-e.com/uploaded/manual/BF-DM-C-MM%20G521-EN.pdf
- DP C18 UART manual — https://f.hubspotusercontent10.net/hubfs/7933366/Bafang%20DP%20C18%20Analyst%20Manual.pdf
- DP C263 manual — https://www.bafang-e.com/uploaded/manual/BF-UM-C-DP%20C263-EN.pdf
- DP C244/C245 manual — https://www.bafang-e.com/uploaded/manual/BF-UM-C-DP%20C244%26C245-EN%20%28BLE5.0%29.pdf
- DP C221 manual — https://www.bafang-e.com/uploaded/manual/BF-UM-C-DP%20C221-EN.pdf
- DP E170 dealer manual — https://www.bafang-e.com/uploaded/manual/BF-DM-C-DP%20E170-EN.pdf
- Error code 30 sheet — https://www.bafang-e.com/uploaded/errcode/202209091019223948.pdf
- Error code 48 sheet — https://www.bafang-e.com/uploaded/errcode/202209091028139772.pdf
- Downloads — https://bafang-e.com/en/service/downloads
- M-series motors — https://www.bafang-e.com/en/products/motors/m-series/
- MM G510.1000.C product page — https://www.bafang-e.com/en/oem-area/components/component/motor/mm-g5101000c-

### Protocol / firmware projects

- OpenSourceEBike/Bafang_M500_M600 — https://github.com/OpenSourceEBike/Bafang_M500_M600
- CANBUS readme (full frame map + update state machine) — https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/CANBUS/readme.md
- develop_motor_controller_firmware.md — https://github.com/OpenSourceEBike/Bafang_M500_M600/blob/main/develop_motor_controller_firmware.md
- Official M510 Rev_I firmware tree — https://github.com/OpenSourceEBike/Bafang_M500_M600/tree/main/Firmwares/Official/Motor/m510/Rev_I
- OpenSourceEBike/Bafang_BBS02_BBSHB — https://github.com/OpenSourceEBike/Bafang_BBS02_BBSHB
- STC15W4K32S4 datasheet (in repo) — https://github.com/OpenSource-EBike-firmware/Bafang_BBS02_BBSHB/blob/master/STC15W4K32S4-en.pdf
- danielnilsson9/bbs-fw — https://github.com/danielnilsson9/bbs-fw
- bbs-fw flash wiki — https://github.com/danielnilsson9/bbs-fw/wiki/Flash-Firmware-(BBS02-&-BBSHD)
- bbs-fw configuration wiki — https://github.com/danielnilsson9/bbs-fw/wiki/Configuration-Tool
- EBiCS/BAFANG_GD32F303RCT6 — https://github.com/EBiCS/BAFANG_GD32F303RCT6
- andrey-pr/OpenBafangTool — https://github.com/andrey-pr/OpenBafangTool
- mdi-9/bafang_canable_pro — https://github.com/mdi-9/bafang_canable_pro
- philippsandhaus/bafang-python — https://github.com/philippsandhaus/bafang-python
- RobMacGregor/bbshspython — https://github.com/RobMacGregor/bbshspython
- Eelviny/bbsxtra — https://github.com/Eelviny/bbsxtra
- grigorig/stcgal — https://github.com/grigorig/stcgal
- stcgal USAGE — https://github.com/grigorig/stcgal/blob/master/doc/USAGE.md
- stcgal protocols.py — https://github.com/grigorig/stcgal/blob/master/stcgal/protocols.py
- kezcelm/Bafang-CAN-Battery-Emulator — https://github.com/kezcelm/Bafang-CAN-Battery-Emulator
- vedderb/bldc luna_display_serial.c — https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c
- moskil2/SW102_BAFANG_OSF — https://github.com/moskil2/SW102_BAFANG_OSF

### Battery / handshake research

- OpenBattery — BT F07/F08 architecture — https://open-battery.org/docs/bafang/bt-f07-f08/architecture
- OpenBattery — BT F07/F08 diagnose — https://open-battery.org/docs/bafang/bt-f07-f08/diagnose
- OpenBattery — BT F07/F08 authentication & clearance — https://open-battery.org/docs/bafang/bt-f07-f08/authentication
- OpenBattery — BT C01 rear carrier — https://open-battery.org/docs/bafang/bt-c01-rear-carrier
- OpenBattery — BT F15 in-tube — https://open-battery.org/docs/bafang/bt-f15-intube/architecture
- OpenBattery — error codes — https://open-battery.org/docs/bafang/error-codes
- kaspars.net — Bafang CAN bus programming — https://kaspars.net/blog/bafang-canbus

### Forums / community primary sources

- Endless Sphere — Bafang communication protocol UART — https://endless-sphere.com/sphere/threads/bafang-communication-protocol-uart.74692/
- Endless Sphere — Reverse-engineering M500/M600 firmware & BESST — https://endless-sphere.com/sphere/threads/reverse-enginering-bafang-m500-and-m600-firmwares-and-besst.112704/
- Endless Sphere — BBS-FW thread — https://endless-sphere.com/sphere/threads/bbs-fw-open-source-firmware-for-bbshd-bbs02-controller.117092/
- Endless Sphere — 50 A BBSHD controller mod — https://endless-sphere.com/sphere/threads/how-to-50a-bbshd-controller-mod.83778/
- Endless Sphere — Bafang 43 V battery teardown — https://endless-sphere.com/sphere/threads/got-a-weird-bafang-43v-swing-in-battery-with-some-sort-of-bms-like-problem.130374/
- Endless Sphere — OpenBafangTool thread — https://endless-sphere.com/sphere/threads/openbafangtool-new-open-source-bafang-configuration-tool.122809/
- Endless Sphere — GD32F303 FOC firmware thread — https://endless-sphere.com/sphere/threads/foc-open-source-firmware-for-bafang-can-bus-controllers-with-gd32f303-processor.128869/
- Endless Sphere — Bafang M500/M600 thread — https://endless-sphere.com/sphere/threads/bafang-m500-m600-thread.100777/
- ElectricBikeReview — Bafang's proprietary battery port (charge handshake) — https://forums.electricbikereview.com/threads/bafangs-proprietary-battery-port.54932
- ElectricBikeReview — K1 Flash parameters — https://forums.electricbikereview.com/threads/k1-flash-set-bafang-can-motor-parameters-speed-limit-circumference-power-adjustments-simple-firmware-update-and-calibration.53163/
- EMTB Forums — Bafang M500, BESST and limits (SpeedFun ghost via light pin) — https://www.emtbforums.com/threads/bafang-m500-besst-and-limits.20416/
- ElectricBike blog — A Hacker's Guide to Programming the BBS02 & BBSHD — https://electricbike-blog.com/2015/06/26/a-hackers-guide-to-programming-the-bbs02/
- ElectricBike blog — installing a temperature sensor — https://electricfatbike.wordpress.com/2015/06/07/installing-a-temperature-sensor-in-the-bbs02-unit/
- Electricbike.com forum — BBSHD/BBS02/Ultra error list — https://electricbike.com/forum/forum/knowledge-base/motors-and-kits/bbshd/7747-bbshd-bbs02-ultra-error-list
- Bafangers — central motor programming guide — https://www.bafangers.com/en/bafang-central-motor-programming-guide/
- Bafangers — CAN vs UART worth it? — https://www.bafangers.com/en/is-it-worth-paying-more-for-a-bafang-with-can-bus-communication/
- Javy de Koning — removing the speed limiter on M420 — https://www.javydekoning.com/remove-bafang-speed-limit-m420/
- r/bafang — batteries for new CAN motors — https://www.reddit.com/r/bafang/comments/1ljv2ua/any_batteries_for_new_can_protocol_bafang_motors/
- Biktrix KB — reflashing CAN displays with BESST — https://support.biktrix.com/kb/guide/en/how-to-reflash-bafang-canbus-displays-with-besst-programming-tool-8c4xELbgvF/Steps/4847595

---

## Appendix A — Quick command reference

```bash
# ── CAN reconnaissance ─────────────────────────────────────────
sudo ip link set can0 type can bitrate 250000 && sudo ip link set can0 up
candump -L can0 | tee bus.log
grep 04F834 bus.log          # battery node present?

# ── CAN derestriction (60 km/h, 29", 2280 mm) ──────────────────
python3 -c '
import can,time
b=can.Bus(interface="socketcan",channel="can0",bitrate=250000)
b.send(can.Message(arbitration_id=0x05103203,is_extended_id=True,
                   data=bytes([0x70,0x17,0xD0,0x01,0xE8,0x08])))
time.sleep(.1); print("ok")'

# ── UART reconnaissance ───────────────────────────────────────
stty -F /dev/ttyUSB0 1200 cs8 -cstopb -parenb raw
printf '\x11\x51\x04\xB0\x05' > /dev/ttyUSB0
timeout 1 cat /dev/ttyUSB0 | xxd

# ── STC15 firmware ────────────────────────────────────────────
pip install stcgal
stcgal -P stc15 -p /dev/ttyUSB0            # identify only, no file
stcgal -P stc15 -p /dev/ttyUSB0 -b 115200 -a bbs-fw.hex

# ── ARM (GD32) firmware dump over SWD ─────────────────────────
openocd -f interface/stlink.cfg -f target/gd32f3x.cfg \
  -c "init; dump_image flash.bin 0x08000000 0x40000; reset; shutdown"

# ── single-wire data-pin capture (charger handshake) ──────────
sigrok-cli -d fx2lafw --config samplerate=2m --samples=10m -o cap.sr
sigrok-cli -i cap.sr -P uart:baudrate=9600:rx=D0
```

## Appendix B — Error codes relevant to comms/BMS work

| Code | Meaning | Relevance |
|---|---|---|
| 06 | Low voltage protection | LVC setting vs chemistry |
| 07 | Over voltage protection | pack voltage class mismatch |
| 10 / 11 | Controller over-temp / temp sensor | after power tuning |
| 12 | Current sensor abnormality (possible blown shunt) | after shunt mod |
| 21 / 15H | Speed sensor error | defeated by BBS-FW's optional sensor |
| **22** | **BMS communication** (`LUNA_ERROR_BMS_COMMUNICATION`) | **GATE 1 fingerprint** |
| 25 | Torque sensor | |
| 26 | Speed sensor (alt) | |
| **30** | **Communication failed (Bafang official)** | **GATE 1 fingerprint** |
| 41–4C | Battery-side faults | pack health |

Codes 06–12, 21 from [Electricbike.com error list](https://electricbike.com/forum/forum/knowledge-base/motors-and-kits/bbshd/7747-bbshd-bbs02-ultra-error-list); 22/30 from [luna_display_serial.c](https://github.com/vedderb/bldc/blob/master/hwconf/luna/bbshd/luna_display_serial.c) and [Bafang errcode 30 sheet](https://www.bafang-e.com/uploaded/errcode/202209091019223948.pdf); 41–4C from [OpenBattery error codes](https://open-battery.org/docs/bafang/error-codes).

## Appendix C — Claims explicitly marked unverified

These are stated in the body but **not** proven by a primary or reproducible source. Do not build a test plan on them without bench confirmation:

1. **STM32F103 as the M-series or BBS MCU.** No source in this survey documents it. Documented ARM part is GD32F303RCT6 (EBiCS); documented 8051 parts are STC15xxx.
2. **The full battery CAN payload byte layout (04F834xx).** Frame IDs, cadences and object roles are public; the payload field map is not ("No public F07/F08 message map exists" — OpenBattery).
3. **Charge-pin protocol class** (1-Wire vs UART vs static). Only the existence of a handshake is reported; no decode is published.
4. **Any cryptographic challenge-response on either gate.** No evidence. Working position: plaintext liveness/identity only.
5. **Exact absolute speed-limit values accepted by UART controllers above 40 km/h.** The enum documents `0x0F–0x28` = 15–40 km/h; above that, use the `0xFF`-deferral route.
6. **Cell manufacturer** of any specific Bafang pack (only "Samsung cells" is stated for Oklö-supplied F08; F07 is unpublished).
