---
title: "Bosch Smart System (BES3) — Transport Surface Map (verified 2026-11)"
status: draft
tags: [analysis, bosch, bes3, smart-system, usb, ble, can-fd, mcsp, ldi]
vendor: Bosch
evidence: cited
---

# Bosch Smart System (BES3) — Transport Surface Map (verified 2026-11)

> **Scope:** The BES3 (2022+, "smart system") drive unit exposes **three distinct transports**, not one. This corrects the earlier "BES3 = CAN FD" shorthand, which is true but incomplete. All three are documented below from primary reverse-engineering repos.

## The three surfaces

| Transport | Physical | Protocol | Doc source | Reach |
|-----------|----------|----------|-----------|-------|
| **USB-C** (diagnostic) | USB-C on drive unit | **"MCSP"** (proprietary) | rweijnen/bosch-bes3-reader | ~895 registry addresses, ~363 answer |
| **BLE** (diagnostic + telemetry) | BLE GATT | **MCSP over BLE** + LDI | radiohound/bosch-smart-system-ble | 174 request-reachable, 193 report data |
| **CAN FD** (internal bus) | CAN-H/CAN-L | raw CAN FD | EMTB forums / gregyedlik | bike↔BMS handshake, battery status |

The BLE and USB surfaces live under Bosch's BLE base UUID `0000xxxx-eaa2-11e9-81b4-2a2ae2dbcce4`. USB gets the **electrical internals**; BLE gets the **rider/HR/UI surface**; the **charge-control surface is sealed on both**.

## 1. USB-C "MCSP" — rweijnen/bosch-bes3-reader

- **Repo:** https://github.com/rweijnen/bosch-bes3-reader (MIT code, CC BY 4.0 data) — live tool at https://remkoweijnen.nl/bosch-bes3-reader/
- **What it reads:** drive unit, both battery slots, remote, head unit, connect module, ABS — serials, product codes, HW/SW versions, **speed limits, region configuration**.
- **`src/address-registry.json`** = ~895 addresses, each with identity/decode/provenance. `REGIO_SPEED_CONFIGURATION` resolves to a *named* class, e.g. **"Europe, 45 km/h (S-Pedelec class)"**.
- **Writes are narrow + opt-in** (each behind a button + confirm):
  - `SET_UDAM_VALUES_PARAMETERS` — set assist level / max speed / acceleration for *one* assist mode, **clamped to the mode's own reported min/max** (so it can't exceed what the mode already permits).
  - Reset-to-default per mode; "start in last-used mode" flag.
  - These mirror Bosch Flow's own consumer-tier RPCs (confirmed by decompiling Flow) — **no dealer/HSM gate**.
- **What it deliberately does NOT write:** tuning, region/speed-class changes, licensing/authorization systems. The 25→45 km/h region swap is **not** reachable here.

## 2. BLE — radiohound/bosch-smart-system-ble

- **Repo:** https://github.com/radiohound/bosch-smart-system-ble (docs+data CC BY 4.0, by redundo.app) — verified on BDU3740 (Performance Line CX, fw 20.x) + preliminary SX.
- **Channels:** diagnostic `0x0011` (rich `0x30` telemetry) and official **LDI** `eb21` (Apache-2.0, spec V1.0, any accessory can read).
- **Frame format:** notification packs length-prefixed frames; first byte = type (`0x30` telemetry, `0x10` status, `0x20` handshake, `0x60/0x70` stored-log). Telemetry = one-field protobuf: `30 <len> <idHi> <idLo> 08 <varint>`.
- **Verified field scalings (byte-exact):**
  - motor power `98-5D`, rider power `98-5B` → **watts**
  - rider torque `98-14` ÷20 = N·m (r=1.000 vs LDI)
  - cadence `98-5A` ÷2; speed `98-2D` ÷100 km/h (integrates to odometer ±0.3%)
  - delivered energy `80-9C` Wh; remaining energy `80-91` ÷10 Wh
  - battery temp `80-8B` zigzag(raw)/10 °C; motor torque `98-15` ÷20 N·m
- **Startup handshake:** the bike drives a staged `0x40AA`/`0x40A9` MobileApp handshake (STAGE5→9). Answer it → subscribe `0x0011` immediately. The "boot-window kill" is a **mute subscribe** (subscribe during boot without answering the handshake), not a timing race. Subscribing *too early* leaves the channel dead for the whole power cycle; re-subscribing recovers it.
- **The write channel has NO cryptographic handshake** — the "handshake blob" some sources describe is a **cleartext config key**. Third-party bonded apps can write assist-mode config and the bike applies it. Write request grammar: `30 05 40 80 <idHi> <idLo> 00`.
- **Derestriction is foreclosed by the protocol**: `90-92` caps assist cut-off at 3200 (32.00 km/h) on the CX; a write of 3541 was refused four times. **A refusal is silent** — both applied and refused writes reply `C0`; only the payload differs (`08 01` = applied, empty = declined). Judge by re-reading, never by the ack.
- **Reachability of Remko's ~895 addresses over BLE:** 174 answer a request; 473 refuse, split into `DENIED`/`NO_ROUTE_FOUND`/`UNSUPPORTED`/`NOT_READY` (not one wall); 19 report only while riding → **193 report data**.
- **Stored-log:** the bike keeps its own ride summary (`A2-4x` activity: avg/max power, cadence, speed, calories, `A2-54 RIDER_ENERGY_SHARE` rider-vs-motor split, ±1–2%).

## 3. CAN FD — internal bus (see [[02-Analysis/Notes/Bosch CAN Bitrate UDS]])

- 500 kbit/s arbitration + 2 Mbit/s data phase, 64-byte frames.
- Carries the bike↔BMS challenge-response (0x72/73→0x80/81) and battery status broadcasts.

## 4. Display head unit (Kiox) — the ONE published Bosch MCU

From a Pedelecforum teardown (via brandonrc/bosch-ebike — https://github.com/brandonrc/bosch-ebike):

| Part | P/N | Role |
|------|-----|------|
| CPU | **STM32F469IIH6** | Kiox display SoC (STM32F4 series, Cortex-M4) |
| Flash | W25M512JV (Winbond) | 512 Mbit SPI NOR |
| RAM | W9864G6KH (Winbond) | 64 Mbit SDR SDRAM ×16 166 MHz |

> **Correction to prior note:** "no Bosch MCU part number is published" was too broad. The **display head unit** MCU is documented (STM32F469IIH6). The **drive unit** MCU remains unpublished — no teardown has named it. Keep the two distinct.

## 5. Navigation tiles — the exact crypto boundary (custom Kiox screens)

The Kiox has no onboard maps — the Flow app **streams vector tiles to the display over BLE** as RPC frames (`SET_TILE_CONTENT` = `8D-2B`). The tile *format* is fully decoded and reproducible byte-for-byte, but **display is gated by Bosch crypto** that can't be forged from the client alone.

- **Protocol model (VERIFIED two ways — live HCI capture + Flow's own encoder via `jadx`):**
  ```
  SetTileContent{ 1: TilePosition[], 2: TileContent }
  TileContent    { 1: tileIndex, 2: Layer[] }
  Layer          { 1: styleIndex, 2: Shape[] }
  Shape          { 1: RelativePoint[] }
  RelativePoint  { 1: x, 2: y }        # 0..159 px per 160×160 tile
  ```
- **Colors** come from a style table (ARGB + lineWidth) the phone sends first; style 0 = white (route), style 1 = grey (roads). Kiox shows ~1 tile + preloads a 3×3 ring.
- **The wall:** tiles are accepted but not *displayed* without Bosch's cryptographic authorization — characterized from the handshake + decompiled `securestore`/keystore code. Net: you can build your own map bytes; you cannot make the display render them.
- **Decompile method that works:** Flow (`com.bosch.ebike.onebikeapp`) is **native Kotlin, not Flutter** → `jadx` reads it cleanly. `TileConversionKt` = map encoder; `securestore`/keystore = auth boundary. For iPhone captures (locked bootloader blocks HCI export on some Android), use Apple's PacketLogger `.pklg` in a `sysdiagnose`.

> Full byte spec in radiohound's `NAV-PROTOCOL.md`; narrative in `FINDINGS.md` §6.

## 6. Full BES3 address registry — structure (rweijnen, 895 addresses, CC-BY-4.0)

`src/address-registry.json` enumerates **895 addresses across exactly 10 components**. This is the complete known datapoint surface of the Smart System (much of it from Flow decompile; per-field `confirmed` flags must be respected).

| Component | Fields |
|-----------|--------|
| RemoteControl | **297** |
| DriveUnit | **206** |
| Battery | 95 |
| Battery2 | 75 |
| HeadUnit | 68 |
| AntiLockBrakeSystem | 57 |
| ConnectModule | 49 |
| MobileApp | 34 |
| BoschDiagnoseApp | 10 |
| CanTestNode | 4 |

**Aggregate flags:** 802 readable · 441 subscribable · 145 confirmed · **34 writable**. Kinds: 517 `unknown`, 100 `uint`, 98 `bool`, 50 `string`, 37 `enum`, 35 `normFactor`, 30 `submessage`, 19 `uint32List`, + rare (`deactivationProof`, `certificateBytes`, `assistModeColors`, `tuningDetection`, `serviceDue`, `unixTimestamp`).

### The 34 writable fields (the entire client-side write surface)

Security-relevant, in order of interest:

| Field | Addr | Kind | Note |
|-------|------|------|------|
| `MAXIMUM_ASSISTANCE_SPEED_IBD` | **6210** | normFactor ÷100, km/h | **The dealer speed-limit write.** "IBD" = independent bike dealer. Registry marks writable, but **NOT confirmed on hardware** — cross-ref radiohound's `90-92` clamp (writes past 32.00 km/h silently refused). |
| `BATTERY_KEY_LOCK_NUMBER` | **6195** | unknown | Anti-theft battery↔bike binding. Writable per registry, unconfirmed. |
| `REAR_WHEEL_CIRCUMFERENCE_USER` | 6185 | normFactor ÷10, mm | Known speed-spoofing vector (bigger circ → higher speed readout). |
| `SO_C_UPPER_LIMIT` / `SO_C_LOWER_LIMIT` | 162/163, 674/675 | uint % | Battery charge window (both Battery + Battery2). |
| `RESET_UDAM_VALUES` / `RESET_RIDE_STATISTICS` | 4244/4237 | cmd | Reset assist-mode params / trip stats. |
| `START_ASSIST_MODE_CONFIGURATION` | 6180 | enum | 0=not set, 1=last-used, 2..6=position N. "no dealer/HSM gate found" (per note). |

Consumer-tier writables (safe): `BIKE_LIGHT` 6172, `HIGH/LOW_POWER_PORT_ACTIVE` 6194/6193, `WALK_ASSIST_CONFIGURATION` 6182, plus RemoteControl `LANGUAGE`/`UNITS`/`TIME`/`TIME_FORMAT`/`LED_COLORS`/`SERVICE_DUE`, HeadUnit `BUZZER`/`LCD_TEST_MODE`, Battery `LED_TEST_MODE`/`LED_TEST_PATTERN_ON`/`BUTTON_TEST_MODE`.

> ⚠️ **Provenance discipline:** `confirmed=false` on nearly all of these — they come from Flow decompile / `addresses.js` inference, NOT live hardware writes. Treat `MAXIMUM_ASSISTANCE_SPEED_IBD` and `BATTERY_KEY_LOCK_NUMBER` as **leads to test on hardware**, not established capability. The one *hardware-verified* fact remains radiohound's: writes past the 32 km/h clamp are refused.

## References
- https://github.com/rweijnen/bosch-bes3-reader (USB-C MCSP, ~895 addresses — full registry in `src/address-registry.json`)
- https://github.com/radiohound/bosch-smart-system-ble (BLE 0x0011 + LDI eb21 + nav tiles)
- https://github.com/brandonrc/bosch-ebike (Kiox teardown: STM32F469IIH6)
- https://github.com/br-g/bosch-powerpack-diag (BES2 UDS)
- https://github.com/gregyedlik/handshake (bike↔BMS handshake)
