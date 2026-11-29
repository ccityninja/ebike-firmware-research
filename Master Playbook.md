---
title: Master Playbook — eBike Firmware & Hardware Hacking
type: MOC
tags: [moc, master-playbook, ebike-firmware, kill-chain, dealer-access, free-tooling]
date_created: "2026-11-28"
---

# 🛠️ Master Playbook — eBike Firmware & Hardware Hacking

> **One note to rule the whole vault.** This is the single entry point: the full
> kill-chain, the per-brand unlock decision tree, the dealer-access reality, and
> the $0 toolchain — every section links down into the detailed notes.
>
> **Scope:** authorized security research on embedded systems. Every claim is
> cited to a real source in the linked notes; hypotheses are explicitly flagged
> with a measurement procedure, never asserted as fact.

---

## 0. The three-word summary

| You want | The answer | Jump to |
|---|---|---|
| **Speed / region unlock** | Depends on brand — one line each | §2 |
| **Dealer-level access** | Free on Brose, $0 research on Bosch, $150 dongle on Shimano | §3 |
| **Third-party battery / charger** | BMS handshake is the gate — trivial on 7/8 platforms | §4 |
| **A plan, end to end** | The kill-chain | §1 |

---

## 1. The kill-chain (every attack, in order)

Six stages. Each links to the workflow note that has the actual commands.

```
 RECON ──▶ TEARDOWN ──▶ EXTRACT ──▶ STATIC RE ──▶ DYNAMIC ──▶ PERSIST
```

| Stage | What you do | Workflow note | Key tool (free) |
|---|---|---|---|
| **1. Recon** | Identify MCU, bus, firmware before opening | [[05-Tools/Workflows/Initial Target Recon]] | `lsusb`, `strings`, FCC teardown photos |
| **2. Teardown** | Open the unit, find debug pads | [[05-Tools/Workflows/Hardware Teardown]] | hot-air, multimeter |
| **3. Extract** | Dump flash via SWD/JTAG/BDM/SWIM | [[05-Tools/Workflows/Firmware Extraction]] | OpenOCD, binwalk, `[[05-Tools/Scripts/binwalk-extractor]]` |
| **4. Static RE** | Disassemble, find maps & secrets | [[05-Tools/Workflows/Static Analysis]] | Ghidra, `[[05-Tools/Configs/Ghidra/ghidra_ebike_setup]]` |
| **5. Dynamic** | Debug, glitch, power-analysis | [[05-Tools/Workflows/Dynamic Analysis]] | OpenOCD/GDB, ChipWhisperer, PicoEMP |
| **6. Persist** | Re-flash, bypass anti-rollback | [[06-Docs/Standards/OTA Updates & Anti-Rollback]] | `[[05-Tools/Scripts/stm32-flasher]]` |

> **Attack-technique deep dives** (when a stage stalls):
> - [[06-Docs/Standards/Fault Injection & Voltage Glitching]] — drop RDP with a glitch
> - [[06-Docs/Standards/Side-Channel Power Analysis]] — recover keys with SPA/DPA
> - [[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — fake the dealer dongle over CAN

---

## 2. Per-brand unlock — the decision tree

**Two worlds.** The OEM closed systems (crypto, dealer tools, dongles) and the
open/parameter platforms (FOSS firmware or serial config). They are attacked
completely differently — pick your brand and follow the branch.

### 2.1 The closed OEM systems (the "hard" half)

```
                     WHAT BRAND IS THE DRIVE UNIT?
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                         │
   ┌────▼─────┐           ┌──────▼──────┐          ┌───────▼──────┐
   │  BROSE   │           │   SHIMANO   │          │    BOSCH     │
   └────┬─────┘           └──────┬──────┘          └───────┬──────┘
        │                        │                         │
  MC9S12XEQ512           STM8 + E-TUBE BPSK       secure-boot, no dump
  (car-ECU silicon)      (SM-PCE02 gated)         (DiagnosticTool + portal)
        │                        │                         │
        ▼                        ▼                         ▼
  ★ FULLY UNLOCKED        ★ battery free;        ★ NO free dealer access
  VVDI/X-Prog/UPA or       drive write = $150     research read-only;
  USBDM (free) → dump      SM-PCE02 dongle        dealer write = paid/
  PFlash+DFlash;                                   black-market only
  WinOLS/TunerPro maps
```

| Brand | MCU | Dealer access | Free path | Note |
|---|---|---|---|---|
| **Brose / Specialized** | MC9S12XEQ512 (HCS12X) + STM32F105 TCU | **Unnecessary — you read the flash directly** | ✅ picopwner + USBDM/Ghidra/TunerPro | [[02-Analysis/Notes/Brose]] |
| **Shimano** | STM8-class + E-TUBE | **Buy SM-PCE02 (~$150)** — hardware, not auth | ⚠ battery-side free (BT-E60xx); drive write = $ | [[02-Analysis/Notes/Shimano]] |
| **Bosch** | secure-boot (no public dump) | **Dealer portal / DiagnosticTool — a wall** | ❌ charger bypass only ($0 parts) | [[02-Analysis/Notes/Bosch]] |
| **Yamaha** | — | solved — emulator works | ✅ | [[02-Analysis/Notes/Yamaha]] |
| **Panasonic** | Renesas M37512 (6502-core, no RDP) | trivially readable | ✅ cheap parallel programmer | [[02-Analysis/Notes/Panasonic]] |

### 2.2 The open / parameter platforms (the "easy" half)

```
   FOSS firmware ────────────────────── Closed, but configurable
   TSDZ2 (OSF)   KT (OSEC)   VESC      ASI  Phaserunner  Kelly  VOTOL  Ananda
      │            │          │         │       │          │      │       │
   flashable   flashable  flashable  serial  serial     serial serial nothing
   + source    + source   + source   config  config     config config
                                        └── CANopen / J1939 ──┘
```

- **No cryptographic pack authentication anywhere in this set.** The headline
  result of the study — see [[02-Analysis/Notes/00-Index]] cross-cutting finding #1.
- **The display is the trust anchor** on UART platforms (TSDZ2/KT) — a $4 MCU
  on the bus owns speed/assist policy. Cheapest attack in the vault.
- Full 8-platform comparison: [[02-Analysis/Notes/00-Index]]
- Brand notes: [[02-Analysis/Notes/TSDZ2]] · [[02-Analysis/Notes/KT_Generic]] · [[02-Analysis/Notes/VESC_Based]] · [[02-Analysis/Notes/ASI_Accel]] · [[02-Analysis/Notes/Phaserunner]] · [[02-Analysis/Notes/Kelly]] · [[02-Analysis/Notes/VOTOL]] · [[02-Analysis/Notes/Ananda]]

---

## 3. Dealer-level access — cost & feasibility matrix

**The single highest-leverage question in the vault.** "Dealer access" means
four different things across brands:

| Brand | What "dealer access" actually is | $0 achievable? | The free tool / route |
|---|---|---|---|
| **Brose/Specialized** | Flash read + map edit | ✅ **Yes** | [CTXz/stm32f1-picopwner](https://github.com/CTXz/stm32f1-picopwner) (TCU) + [USBDM](https://github.com/USBDM) (HCS12 BDM) + **Ghidra**/**TunerPro** (maps) |
| **Shimano** | E-TUBE write via SM-PCE02 | ⚠ **Partial** | [BT-E60xx](https://github.com/gregyedlik/BT-E60xx) (battery, free) · [Chrismettal/Shimano-E-Tube](https://github.com/Chrismettal/Shimano-E-Tube) (protocol RE); drive write still wants the $150 dongle |
| **Bosch** | DiagnosticTool + Partner Portal | ❌ **No** | [rweijnen/bosch-bes3-reader](https://github.com/rweijnen/bosch-bes3-reader) + [gregyedlik/handshake](https://github.com/gregyedlik/handshake) = read-only; charger 5 V bypass = $0 parts |
| **Panasonic** | Flash dump (no RDP) | ✅ **Yes** | cheap TL866/CH341A-class programmer |

> **Deep dive:** [[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — the
> strategy for emulating Trek DST / SM-PCE1 / Bosch BEP dongles over CAN ISO-TP,
> speaking UDS `0x27` SecurityAccess + `0x34` RequestDownload, instead of
> cracking the crypto.
>
> **The $0 version:** [[06-Docs/Standards/Dealer Access — Free Path]] — full
> per-brand free routes (Brose ✅ / Panasonic ✅ / Shimano ⚠ / Bosch ❌) with the
> open tool that replaces every paid dealer tool.
>
> **What access buys you:** [[06-Docs/Standards/Dealer Access — Parameter Surface]] —
> the dealer session exposes speed/region/wheel/assist, but *not* battery or phase
> current limits, which live in motor-control firmware. "More amps" is a
> controller/firmware project, not a dealer-session one.

---

## 4. BMS / charger handshake elimination

The gate to third-party batteries and chargers. **Trivial on 7/8 platforms** —
only the OEM closed systems (Bosch challenge 0x72/0x73, Brose CAN challenge,
Shimano BMS-validates-motor) actually gate on crypto.

| Route | When to use | Note |
|---|---|---|
| **Spoof / replay** | CAN/SMBus frames, no crypto | [[06-Docs/Standards/BMS Handshake Elimination]] |
| **Bypass (5 V sense pin)** | Brose/Specialized charger | [[02-Analysis/Notes/Brose]] §10.2 |
| **Replace / transplant BMS** | keep OEM board, new cells | [[02-Analysis/Notes/Bosch]] §10.3 |

- Standards: [[06-Docs/Standards/Smart Battery System (SBS)]] · [[06-Docs/Standards/SMBus 2.0-3.0]]
- Script: [[05-Tools/Scripts/bms-smbus-decoder]] — sniff + spoof with Arduino/STM32

---

## 5. The $0 toolchain (free equivalent of every paid tool)

| Paid tool (what it does) | Free equivalent | Replaces |
|---|---|---|
| VVDI-Prog / X-Prog / UPA-USB (HCS12 unlock) | [USBDM](https://github.com/USBDM) + OpenOCD | Brose motor dump |
| ST-Link (SWD) | ST-Link V2 clone (~$3) | all STM32 |
| Segger J-Link | OpenOCD + ST-Link/BMP | debug + RDP |
| WinOLS (ECU maps) | **TunerPro** + Ghidra | map discovery |
| IDA Pro | **Ghidra** / radare2 | disassembly |
| SM-PCE02 ($150) | *(no free drive-write yet)* | Shimano flash |
| ChipWhisperer Pro | **ChipWhisperer-Lite** / PicoEMP | fault injection |
| DiagnosticTool 3 | *(no free equivalent — social/black-market only)* | Bosch dealer write |

Full tool index: [[00-Meta/MOCs/Tools Index]] · [[00-Meta/MOCs/Hardware]] · [[06-Docs/Community/Community Resources]]

---

## 6. Quick nav — everything else

- **Home:** [[index]] · [[00-Meta/MOCs/Master Index]]
- **Standards:** [[00-Meta/MOCs/Standards]] · [[06-Docs/Standards/CAN 2.0A-B Specification]] · [[06-Docs/Standards/CAN FD Specification]] · [[06-Docs/Standards/ISO 11898]] · [[06-Docs/Standards/UDS (ISO 14229)]] · [[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]]
- **Patches / speed unlocks:** [[00-Meta/MOCs/Patches]]
- **MCU pinouts:** [[00-Meta/MOCs/Hardware]] (7 pinouts: STM8S105, GD32F303, TMPM475, MC9S12X, Renesas M37512, STM32F4, STM32F103)
- **BLE app channel:** [[06-Docs/Standards/BLE (Scooter App Channel)]]
- **Signing / crypto:** [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]]

---

## Tags

#master-playbook #moc #ebike-firmware #kill-chain #dealer-access #free-tooling
