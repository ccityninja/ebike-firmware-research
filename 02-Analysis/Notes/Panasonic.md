---
tags: [analysis, panasonic, gx0, gx-ultimate, gxm, powerplus, fit, fit-20, canopen, uart, challenge-response, hmac-sha1, battery-auth, bms, charger-handshake, speed-unlock, derestriction, rensesas, m37512]
vendor: Panasonic
system: GX0 / GX Ultimate / GX Power Plus / GXM (classic) + FIT 1.0 / FIT 2.0 (Biketec CANopen)
date_created: "2026-11-28"
status: research-complete
confidence: mixed (OEM-documented where cited to Panasonic official manuals / CiA newsletter; battery challenge-response is community-reverse-engineered — see §7 sources)
related:
  - "[[02-Analysis/Notes/Bafang]]"
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Brose]]"
  - "[[00-Meta/MOCs/Patches]]"
  - "[[06-Docs/Standards/BMS Handshake Elimination]]"
  - "[[06-Docs/Standards/CAN FD Specification]]"
---

# Panasonic GX / FIT — Firmware / Hardware / Bus Protocol Research

> **⭐ TL;DR (plain English):** "Panasonic e-bike" isn't one thing — it's three
> different systems sharing a brand name. The good news: Panasonic drive units
> are among the *easier* ones to work with, because their brain chip (a
> Renesas M37512) has **no read-protection** — you can read the software out
> with a cheap programmer. No free replacement firmware exists yet, but reading
> and understanding the stock firmware is genuinely doable.

> **The one thing to understand first.** "Panasonic e-bike" is **three completely different systems** that share a brand name but have nothing in common at the comms layer. Treating them as one is the #1 error in every forum thread on this topic. They are:
>
> 1. **Classic Panasonic (no FIT)** — GX0 / GX Ultimate / GX Power Plus / GXM, ~2015–2021. Proprietary serial link. **The 160-bit challenge-response battery lives here.**
> 2. **Panasonic + FIT 1.0** — GX Ultimate Pro FIT etc., running **Biketec's FIT CANopen stack v1**.
> 3. **Panasonic + FIT 2.0** (and the newest 2026+ **CAN-Bus** systems) — updated Biketec CANopen / proprietary CAN.
>
> The deep security research (the challenge-response auth) is all in world #1. Worlds #2/#3 are *standard CANopen* — documented, sniffable, and a completely different (arguably easier) attack surface. Every claim below is cited; `[COMMUNITY]` marks reverse-engineered findings with the thread/repo named.

---

## 1. Overview — product lines and the three comms worlds

Panasonic is unusual: it is **both** a cell maker (the 18650/21700 cells inside many competitors' batteries) **and** a mid-drive OEM. That dual role matters — the battery side is where Panasonic's security engineering actually got serious, because they sell cells and battery *systems* to bike brands (Flyer, Kalkhoff, Victoria, Raleigh, Kettler, Hercules, Bulls, Kellys, Crussis, LeaderFox) and had to protect that supply chain.

The motor line, by generation (Panasonic official specs):

| Generation | Motor | Torque | Rated | Weight | Battery interface | Comms |
|---|---|---|---|---|---|---|
| 2015–2018 (classic) | **GX0 / GX Ultimate** | 90 Nm | 250 W | 2.95 kg | proprietary serial | UART (proprietary) |
| ~2018–2021 (classic) | **GX Power Plus** | 75 Nm | 250 W | 3.2 kg | proprietary serial | UART (proprietary) |
| ~2019+ (classic) | **GXM** (GXM105Mg/GXM100/GXM75) | — | 250 W | 2.6–2.8 kg | proprietary serial | UART (proprietary) |
| 2021+ (FIT 1.0) | **GX Ultimate Pro FIT** | 95 Nm | 250 W | — | CANopen (FIT 1.0) | CANopen 500 kbit/s |
| 2023+ (FIT 2.0) | **GX Ultimate Pro FIT** | 95 Nm | 250 W | — | CANopen (FIT 2.0) | CANopen 500 kbit/s |
| 2026+ | GX (latest CAN-Bus) | — | 250 W | — | **CAN** (proprietary) | CAN |

Sources: Panasonic GXM official operating instructions (`https://ebike.eu.panasonic.com/storage/Ebike/downloads/Panasonic%20GXM%20Drive%20Unit_EN_.pdf`), Flyer Panasonic/FIT page (`https://www.flyer-bikes.com/gb-en/discover/technologies/panasonic-fit`), Panasonic GX 2026 catalogue (`https://ebike.eu.panasonic.com/storage/Ebike/downloads/Panasonic%20GXM%20Catalogue%202026_DE_EN_FR_CZ%20%20compressed.pdf`), inSPORTline 2023 manual (`https://www.insportline.eu/upload/file/manual-panasonic-2023-en-web.pdf`).

**The hardware facts that matter for research (GXM manual):**

- **Rated 250 W / 36 V DC**, ISIS crank axle, IPX5 waterproofing.
- **Torque + cadence sensing lives in the bottom bracket.** Two sensor tiers: a **magnetic "waist" sensor** (cadence-only, out-of-phase magnets prevent back-pedal activation) on budget builds, and a **torsion sensor** (cadence + pedal force) on sport builds. The torsion sensor is the analog input the motor controller reads to dose assistance — this is the *actual* thing a derestriction or power-tuning mod has to fool, not just the speed line.
- **Speed sensor:** spoke-mounted magnet + reed/hall sensor, 1–15 mm clearance (spoke type) or 2–4 mm (slim type). **This is the physical attack point for classic-Panasonic derestriction** (§8).

---

## 2. Module communications topology

The single most important structural fact: **world #1 is proprietary serial, worlds #2/#3 are CANopen/CAN.** Draw it as two domains.

### Domain A — classic Panasonic (proprietary UART)

```
 Battery (36 V, Panasonic BMS)          Motor (GX0 / GX Ultimate / GXM)         Display
 ┌─────────────────────────┐           ┌──────────────────────────────┐        ┌──────────┐
 │ Renesas M37512 (8-bit,  │  B+ 36 V  │ Motor MCU                     │        │ LCD /    │
 │  6502-core)             │──────────►│  (torque+tadence ADC,         │        │ Side     │
 │ BMS + fuel gauge        │  B- GND   │   FOC motor drive)            │        │ Display  │
 │ HMAC-SHA1 key in flash  │◄─────────►│                              │        │          │
 └─────────────────────────┘  DATA     └──────────────┬───────────────┘        └──────────┘
        ▲  proprietary UART (challenge-response, §7)     │  proprietary serial
        └────────────────────────────────────────────────┴───────────────────────────────
```

- **Battery↔motor/charger:** proprietary **UART**, framed `FF FF <len> <cmd> <payload> <checksum>` (§7). The security is a **160-bit HMAC-SHA1 challenge-response** — the charger/bike challenges, the battery must answer correctly to enable charge/discharge.
- **Motor↔display:** a second proprietary serial link (the speed/assist/error code path).

### Domain B — Panasonic + FIT (CANopen, from Biketec)

```
 Battery (FIT CANopen node)   Motor (GX Ultimate Pro FIT)   Display (FIT Master Node = NMT manager)   Charger
        │  CANopen 500 kbit/s       │                              │                                    │
        └──────────────────────────┴──────────────────────────────┴────────────────────────────────────┘
                                    single CAN bus, CiA 301 (NMT / SDO / PDO / EMCY / heartbeat), no SYNC
                                    node-IDs assigned at boot by FIT-LSS (dynamic, multi-battery aware)
```

The FIT stack is **documented** (CiA 301-based) — this is the crucial difference from Domain A. Source: CiA CAN Newsletter 4/2024, "An open proprietary CAN solution for electric-powered bicycles" (`https://can-cia.org/fileadmin/cia/documents/publications/cnlm/december_2024/cnlm_24-4_p04_an_open_proprietary_can_solution_for_electric-powered_bicycles_holger_zeltwanger_cia.pdf`).

---

## 3. The FIT CANopen stack — what's actually on the wire (Domains B)

Because FIT is standard CANopen, this is the *best-documented* attack surface in the entire Panasonic ecosystem. Everything here is from the CiA paper, quoted precisely:

- **Base:** CANopen, supporting NMT, heartbeat, SDO, PDO, and EMCY — **except SYNC**, which is not used.
- **Stack:** Biketec uses the **Emotas** CANopen protocol stack.
- **Bit rate:** fixed **500 kbit/s**.
- **Process data:** object dictionary range **6000h–67FFh** (CiA-reserved profile area). PDOs transmitted periodically via configured event timer; up to **32 TPDOs** per device.
- **Boot/download:** bootloader functions are **proprietary**, based on CiA 302 + SDO. This is the firmware-flashing gate for FIT devices (§9).
- **Manufacturer-specific area:** proprietary parameters for **authentication**, statistics, and Biketec-specific functions, plus a node-state parameter.
- **Node-ID config (FIT-LSS):** because a FIT battery must work in **multi-battery** systems, node-IDs are assigned at every boot (not pre-defined). FIT-LSS is a simplified CiA 305 LSS: the LSS identifier is 7 bytes (first bytes of product code `1018 02h` + 4-byte serial `1018 04h`), last byte of product code fixed `00h`. The battery broadcasts an identify message, the **FIT Master Node** (cockpit display, an NMT manager) configures unique node-IDs.
- **Logging:** devices with a Log function expose it at `29FFh` sub-indexes; read as a binary domain object (manufacturer-specific content).
- **EMCY:** standard CiA 301 EMCY with a 5-byte manufacturer field — 1 byte FIT state/code, 1 category, 1 emergency type, 2 error-specific value.
- **Supply voltages:** boot procedure differs for 13.5 V vs 36/48 V devices.

**Why this matters for research:** FIT is *not* secret. It's a published profile. You can attach a CANable/PCAN (see [[05-Tools/Gadgets/usb-can-adapter]]) to the bus, sniff at 500 kbit/s, and read SDO/PDO traffic with standard CANopen tooling. The **authentication** lives in the manufacturer-specific object range — that's the one opaque part worth probing (see §9, §10).

**FIT suppliers** (from the CiA paper): Bafang, Brose, Hirschvogel, Panasonic, and TDCM all supply FIT-compatible motors. So the FIT ecosystem *cross-links* into the Bafang/Brose notes — a FIT battery from one vendor can talk to a FIT motor from another.

---

## 4. Hardware teardown & MCU targets

| Component | MCU / silicon | Notes | Source |
|---|---|---|---|
| **Classic 36 V battery BMS (the auth MCU)** | **Renesas M37512** — 8-bit, 6502-core | Holds the HMAC-SHA1 key in flash. The *primary* extraction target. | RE StackExchange Q24833 (`[COMMUNITY]`) |
| Motor controller (GX0/GXM) | Panasonic-proprietary FOC controller (not publicly identified) | No public teardown; the classic world has no public MCU ID | — |
| FIT motor controller | CANopen node, FIT profile | Vendor stack = Emotas CANopen | CiA paper |
| Battery BMS (FIT) | CANopen FIT-LSS node | Dynamic node-ID | CiA paper |
| Speed sensor | reed/hall + spoke magnet | 1–15 mm gap (spoke) / 2–4 mm (slim) | GXM manual |
| Torque/cadence | bottom-bracket torsion sensor (or magnetic waist sensor on budget) | analog into motor controller | inSPORTline 2023 manual |

**The headline target is the Renesas M37512.** Unlike STM32 (RDP readout protection) or modern secure elements, a 6502-core 8-bit MCU from this era typically has **no hardware read-out protection** — the flash is trivially readable with a cheap programmer once you identify the part and locate the data lines. Dumping it recovers the HMAC key (§7) and unlocks the entire classic-Panasonic battery ecosystem. This is the *practical* difference between Panasonic's "hard" battery auth and, say, Bosch's — Bosch's key sits behind a more hardened MCU with RDP.

---

## 5. Firmware extraction

For the classic world, the path is the M37512 flash dump:

1. Identify the M37512 on the battery BMS board (8-bit, likely in a SOP/QFP package).
2. Locate the SPI/parallel flash or on-chip EEPROM/flash data lines.
3. Read with a universal programmer (TL866/MiniPro-style) — 6502-family parts are broadly supported.
4. Search the dump for the HMAC key (16–20 bytes of high-entropy data, often near a constant string or table).

For the FIT world, firmware lives behind the **proprietary bootloader (CiA 302 + SDO)**. This is the FIT equivalent of Bosch/Shimano's flashing gate. No public tool flashes FIT devices outside the dealer channel — this is an open research gap (§9).

---

## 6. Static analysis

- **Classic M37512:** 6502 disassembly (Ghidra has a 6502/65C02 processor module). Find the SHA-1/HMAC routine (look for the SHA-1 constants `0x5A827999`, `0x6ED9EBA1`, `0x8F1BBCDC`, `0xCA62C1D6`) and the key-loading site. Confirm the challenge-response is HMAC-SHA1 (160-bit digest) vs plain SHA-1 over `key‖challenge`.
- **FIT nodes:** the Emotas CANopen stack is commercial, but the object dictionary (6000h–67FFh + 29FFh log) is published — map the PDOs you sniff (§3) back to the OD to decode telemetry (SoC, current, temperature, node state, auth).

---

## 7. The battery challenge-response — full technical breakdown (Domain A)

This is the deep-dive, and the most security-relevant content in the Panasonic note. Everything is from the Reverse Engineering Stack Exchange question **24833** (`https://reverseengineering.stackexchange.com/questions/24833/unknown-160bit-challenge-response-36v-ebike-battery-protocol`) — a real, high-quality public reverse-engineering effort on the Panasonic 36 V battery (also sold as Victoria, Kalkhoff, Raleigh, Flyer, Kettler).

### 7.1 Packet framing

```
 FF FF  <len>  <cmd>  <payload: n bytes>  <checksum>
  2B     1B     1B         n bytes          1B
```

- **Preamble:** always `FF FF`.
- **Length:** payload length, *excluding* preamble, length, command, and checksum.
- **Command:** the operation code (`B2` = challenge, `D2` = response, etc.).
- **Checksum:** `(0x100 - sum(all data bytes)) & 0xFF` — a simple 8-bit additive checksum, **not** part of the crypto.

### 7.2 The challenge-response exchange

Captured packets (challenge `B2`, response `D2`):

```
Q: FF FF 14 B2 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 3A
R: FF FF 14 D2 F9 33 FF A6 C6 6B 39 26 EF 82 BB 6E DF 63 08 05 8E 96 96 D2 44

Q: FF FF 14 B2 55 55 55 55 55 55 55 55 55 55 55 55 55 55 55 55 55 55 55 55 96
R: FF FF 14 D2 58 3A EE ED C2 F5 C3 B3 95 72 F7 00 25 3A D7 4F 76 C1 2B 96 05

Q: FF FF 14 B2 AA AA AA AA AA AA AA AA AA AA AA AA AA AA AA AA AA AA AA AA F2
R: FF FF 14 D2 AB 01 C4 32 24 1D EF 96 57 5E 7F F0 8A 67 E8 71 7D 16 E3 E6 E8
```

The **challenge is a 20-byte (160-bit) nonce**, the **response is a 20-byte (160-bit) digest**. The researcher logged ~200k challenge-response pairs (published CSV: `https://tbspace.de/content/downloads/flyer_challenges_consecutive.csv.zip`).

### 7.3 What the data tells us

Two observations from the researcher are decisive:

1. **Single-bit changes in the challenge produce completely different responses** — the avalanche effect of a cryptographic hash.
2. **Response entropy ≈ 1.0** — the output is uniformly random.

Combined with the **160-bit length**, this is the textbook fingerprint of **SHA-1** (digest = 160 bits = exactly 20 bytes). The scheme is almost certainly **HMAC-SHA1** with a pre-shared key burned into the battery firmware: `response = HMAC-SHA1(key, challenge)` (or `SHA1(key ‖ challenge ‖ …)`).

### 7.4 Why it's "unsolved" — and what actually breaks it

The reason no public tool impersonates a Panasonic classic battery is **not** that the protocol is secret (it's fully mapped) — it's that **HMAC-SHA1 with an unknown key is a PRF**: from I/O pairs alone you cannot recover the key (that's the entire point of a keyed MAC). You *cannot* "reverse" the response like you can a block cipher.

The only real attack is **key extraction**: get the key out of the Renesas M37512 flash (§5). Once you have it:

1. Build a **battery emulator** (Arduino/STM32 running HMAC-SHA1 over the key) that answers the challenge correctly → use **third-party cells** with a Panasonic charger/bike.
2. Build a **charger emulator** → charge a Panasonic battery with a dumb CC/CV supply.
3. Optionally, sign custom challenges to probe for further commands.

The 160-bit key/HMAC structure is the same *class* of defense as Bosch/Shimano's drive-unit auth — but Panasonic's lands on a **6502 with no RDP**, making the extraction path realistic. This is the key strategic insight: **Panasonic's battery auth is cryptographically strong but physically weak.**

---

## 8. Speed derestriction — the three generations

Derestriction strategy depends entirely on which world you're in:

### World #1 (classic, no FIT) — dumb speed-sensor dongles

No crypto, no CAN. The dongle interposes on the **speed sensor line** and divides the pulse rate (halves the reported speed), so the controller keeps assisting past 25 km/h. Display shows halved speed. Real examples (all are simple "÷2" dividers):

- **SpeedBox 1.0** for Panasonic GX0/GX Ultimate/PowerPlus — 25→50 km/h, "displays actual speed divided by two", no app/BT. (`https://speedbox.fr/en/speedbox-1-0-panasonic/`)
- **SpeedBox 3.0** — unlimited, real-value display, ↑↓↑↓ activation. (`https://www.speedbox-tuning.com/p/speedbox-3-0-for-panasonic`)
- **PearTune 4.0** — individual speed setting, activation code, chip-lock, mileage correction. (`https://en.ebiketuningshop.com/products/peartune-40-fuer-panasonic-tuning-chip`)
- **SpeedFun Furious Evo** — halves displayed data, light-button toggle, "assistance over 60 km/h". (`https://www.speedfun.bike/en/prodotto/speedup-furious-for-panasonic/`)

### World #2/#3 (FIT) — CAN-aware dongles

Because FIT is CANopen, a dumb pulse divider isn't enough — the dongle must speak CAN convincingly (or spoof the speed PDO). Vendors split their products explicitly by FIT version:

- PearTune **MSO 4.0 / MSO 3.0** for FIT 1.0 (MSO = the CAN-aware line).
- PearTune **4.0** for FIT 2.0.
- SpeedBox **1.0 for Flyer / FIT** variant.

The FIT dongle is functionally the *same* trick (lie about speed) but implemented as a **man-in-the-middle on the CAN bus**, rewriting the speed PDO. This is where the FIT reverse-engineering effort (open-source-ebike, BESST-style) comes in — the speed PDO in the 6000h–67FFh range is the target.

---

## 9. Firmware flashing & the FIT bootloader gap

- **Classic world:** no OTA, no public flashing tool. Reprogramming the M37512 is a bench-level flash-write job (same programmer as §5).
- **FIT world:** the bootloader is **proprietary, CiA 302 + SDO based** (CiA paper). This is the analogue of Bosch's dealer-only diagnostic gate. **Open gap:** no public tool flashes FIT devices, and the FIT authentication parameters (§3) are unpublished. For a researcher, mapping the SDO download sequence + auth handshake is the highest-value FIT work item.
- **Dealer tooling:** Panasonic/FIT diagnostics go through the bike OEM's dealer portal (Biketec FIT service tools), not a public app — contrast with Bafang's freely downloadable BESST.

---

## 10. Battery & charger handshake — eliminating the smart charger / OEM battery

This is the "third-party battery / third-party charger" playbook, and it splits cleanly:

| World | Battery auth | Charger auth | Third-party path |
|---|---|---|---|
| Classic (no FIT) | **HMAC-SHA1 challenge-response** (§7) | Same challenge-response to enable charge | **Dump M37512 → recover key → emulate.** Without the key, *no* third-party pack or charger works. |
| FIT 1.0 / 2.0 | CANopen node + manufacturer auth params | CANopen (FIT-LSS battery node) | Sniff SDO/PDO, map auth objects; FIT is multi-battery by design (node-ID assigned at boot), so the *battery slot* is designed to be swappable — the auth is the gate, not the topology. |

**Key point for the "eliminate smart charger" goal:** on the classic world, the charger↔battery handshake is the *same* HMAC challenge-response as bike↔battery. You cannot bypass it with a dumb CC/CV charger **unless** you either (a) recover the key and run a charger-emulator, or (b) re-cell the pack *around* the original BMS (keep the M37512 + auth alive, swap only the cells). Option (b) is the pragmatic move — it preserves the authenticated BMS and sidesteps the crypto entirely. This mirrors the Bosch "5 V charge-port pin bypass" philosophy but is *stronger* on Panasonic: there's no passive bypass pin, the auth is mandatory.

For the FIT world, the equivalent is a **CAN battery emulator** (compare the Bafang CAN battery emulator at `https://github.com/kezcelm/Bafang-CAN-Battery-Emulator` — the FIT version would speak CANopen and answer the manufacturer auth objects, a strictly harder but structurally identical task).

---

## 11. Known vulnerabilities & attack summary

| # | Vulnerability | Severity | Exploitability | World |
|---|---|---|---|---|
| 1 | HMAC key in unhardened 6502 flash (M37512) | **High** | Medium (needs bench dump) | Classic |
| 2 | Speed-sensor line unencrypted → dumb ÷2 dongle | Medium | **Trivial** (plug-in) | Classic |
| 3 | FIT is standard CANopen, documented, 500 kbit/s sniffable | Low–Med | Easy (CAN tool + OD map) | FIT |
| 4 | FIT manufacturer auth params unpublished but not hardware-backed | Med | Research gap | FIT |
| 5 | FIT bootloader proprietary (CiA 302+SDO), no public flasher | — | Blocked (dealer-only) | FIT |

---

## 12. Comparison with other brands

- **vs Bafang:** Bafang CAN battery = plaintext (emulator is trivial, already on GitHub). Panasonic classic = HMAC-gated (emulator requires key recovery). Opposite ends of the difficulty spectrum.
- **vs Bosch/Shimano:** Bosch/Shimano auth sits on hardened STM32/TI MCUs with RDP. Panasonic's auth is cryptographically equal (HMAC-SHA1) but physically weaker (6502, no RDP) — **easier to actually break.**
- **vs Yamaha:** Yamaha's legacy battery protocol is *unencrypted* and has a working open emulator (gamerpaddy/avdweb). Panasonic has the *strongest* battery auth of any brand in this vault.

---

## 13. Tools & workflow pointers

- Sniff classic UART: [[05-Tools/Gadgets/logic-analyzer]] + [[05-Tools/Gadgets/bus-pirate]] (9600-ish UART, 5 V logic, open-drain DATA line).
- Sniff FIT CAN: [[05-Tools/Gadgets/usb-can-adapter]] at **500 kbit/s**, then decode CANopen with `canopen` (Python) or `candump`/`cansend` ([[05-Tools/Scripts/can-sniffer]]).
- Dump M37512: universal programmer (TL866/MiniPro) — 6502-family.
- Static: Ghidra 6502 module (SHA-1 constants hunt).
- Battery emulator: Arduino/STM32 running HMAC-SHA1 (reuse the Bafang emulator as a template, swap the transport for UART+HMAC).

---

## 14. Open research gaps (highest value first)

1. **Recover the M37512 HMAC key** — would unlock the entire classic-Panasonic third-party battery/charger market. A published key or emulator does not exist publicly (as of research date).
2. **Map the FIT manufacturer-specific auth objects** (6000h–67FFh) — needed for a FIT battery emulator.
3. **Reverse the FIT bootloader** (CiA 302 + SDO download sequence) — enables aftermarket FIT firmware flashing.
4. **Identify the classic motor-controller MCU** — no public teardown names it.

---

## 15. Sources

- Reverse Engineering Stack Exchange Q24833 — Panasonic 36 V battery 160-bit challenge-response (packet captures, 200k-pair CSV, M37512 ID): `https://reverseengineering.stackexchange.com/questions/24833/unknown-160bit-challenge-response-36v-ebike-battery-protocol`
- CiA CAN Newsletter 4/2024 — FIT CANopen stack (NMT/SDO/PDO/EMCY, FIT-LSS, Emotas, suppliers): `https://can-cia.org/fileadmin/cia/documents/publications/cnlm/december_2024/cnlm_24-4_p04_an_open_proprietary_can_solution_for_electric-powered_bicycles_holger_zeltwanger_cia.pdf`
- Panasonic GXM Drive Unit official operating/dealer instructions (specs, sensor gaps): `https://ebike.eu.panasonic.com/storage/Ebike/downloads/Panasonic%20GXM%20Drive%20Unit_EN_.pdf`
- Flyer — Panasonic/FIT motors (GX Power Plus 75 Nm / GX Ultimate 90 Nm / GX Ultimate Pro FIT 95 Nm, FIT 2.0): `https://www.flyer-bikes.com/gb-en/discover/technologies/panasonic-fit`
- inSPORTline 2023 Panasonic manual (torque/cadence sensor detail, error codes W-0 M/S/B/C): `https://www.insportline.eu/upload/file/manual-panasonic-2023-en-web.pdf`
- Panasonic GX 2026 catalogue (latest CAN-Bus system, "sharing our CAN bus protocol with battery manufacturers"): `https://ebike.eu.panasonic.com/storage/Ebike/downloads/Panasonic%20GXM%20Catalogue%202026_DE_EN_FR_CZ%20%20compressed.pdf`
- ebike24 — Panasonic Side Color Display (Bluetooth, modes): `https://www.ebike24.com/blog/ebike-panasonic-side-color-display-2022`
- SpeedBox 1.0 / 3.0 for Panasonic (derestriction dongle specs): `https://speedbox.fr/en/speedbox-1-0-panasonic/` , `https://www.speedbox-tuning.com/p/speedbox-3-0-for-panasonic`
- PearTune 4.0 for Panasonic (classic vs FIT 1.0 vs FIT 2.0 split): `https://en.ebiketuningshop.com/products/peartune-40-fuer-panasonic-tuning-chip`
- SpeedFun Furious Evo for Panasonic: `https://www.speedfun.bike/en/prodotto/speedup-furious-for-panasonic/`
- TI SLUA782 — UART-over-CAN-physical-layer LEV battery comms (the classic-Panasonic-style transport, TI bq78350 host): `https://ti.com/lit/pdf/slua782`
- Bafang CAN Battery Emulator (template for a FIT/classic emulator): `https://github.com/kezcelm/Bafang-CAN-Battery-Emulator`

---

## 16. Changelog

- 2026-11-28 — note created; three-worlds (classic / FIT 1.0 / FIT 2.0 + CAN) framework established; challenge-response (§7) and FIT CANopen (§3) fully sourced.
