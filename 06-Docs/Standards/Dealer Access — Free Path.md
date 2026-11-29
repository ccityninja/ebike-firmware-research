---
title: Dealer Access — Free Path ($0)
tags: [dealer-access, free-tooling, bosch, brose, shimano, panasonic, unlock, cost-matrix]
date_created: "2026-11-28"
status: deep-reference
related:
  - "[[06-Docs/Standards/Dealer Tool & Dongle Emulation]]"
  - "[[06-Docs/Standards/Dealer Access — Parameter Surface]]"
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Brose]]"
  - "[[02-Analysis/Notes/Shimano]]"
  - "[[02-Analysis/Notes/Panasonic]]"
  - "[[Master Playbook]]"
---

# Dealer Access — Free Path ($0)

**Scope:** achieving dealer-level access (read/write/config/flash) on the closed
brands **without spending money** — no commercial dealer dongle, no dealer
account, no paid tool. The companion to [[06-Docs/Standards/Dealer Tool & Dongle Emulation]]
(which covers *emulating* the dongle; this covers *avoiding* it entirely).

> **The one-line answer.** Dealer access is **free on Brose and Panasonic**
> (flash is physically readable with open tooling), **partially free on Shimano**
> (battery side solved, drive-unit write still wants a $150 dongle), and
> **not free on Bosch** (no public read/write path exists at any price — only
> read-only research and a $0 charger bypass).

---

## 1. The cost matrix (at a glance)

| Brand | Dealer gate | $0 achievable? | The free route |
|---|---|---|---|
| **Brose / Specialized** | MC9S12XEQ512 secured flash + STM32F105 TCU | ✅ **Yes — full read/write** | picopwner + USBDM + Ghidra/TunerPro |
| **Panasonic (classic)** | Renesas M37512, no RDP | ✅ **Yes — full read** | TL866/MiniPro-class programmer |
| **Shimano** | SM-PCE02 E-TUBE write | ⚠ **Partial** | BT-E60xx battery (free); drive write = $150 dongle |
| **Bosch** | DiagnosticTool + Partner Portal | ❌ **No** | read-only research + $0 charger bypass |

---

## 2. Brose / Specialized — full dealer access, $0 software

The motor controller is an **MC9S12XEQ512** (16-bit HCS12X, car-ECU silicon), and
the security byte was defeated with commodity automotive tooling. The TCU is an
**STM32F105**. Every software piece below is free; the only spend is ~$10 in parts.

### 2.1 The motor controller (HCS12X) — read the maps the dealer tool writes

| Step | Free tool | Replaces (paid) |
|---|---|---|
| Unlock secured flash + dump PFlash/DFlash | **[USBDM](https://github.com/USBDM)** — open-source BDM programmer firmware for HCS12/X + **[OpenOCD](https://openocd.org/)** | VVDI-Prog / X-Prog / UPA-USB ($200+) |
| Disassemble the 16-bit code | **[Ghidra](https://github.com/NationalSecurityAgency/ghidra)** — free S12X/HCS12 loader | IDA Pro |
| Read/edit the calibration & tuning maps (speed/assist in DFlash) | **[TunerPro](http://www.tunerpro.net/)** (free; WinOLS's open sibling) | WinOLS (€700+) |

```bash
# USBDM: flash the open firmware onto a cheap USBDM/BDM-compatible board,
# then talk BDM to the HCS12X. The exact pinout is in
# [[03-Hardware/MCU/MC9S12X HCS12 Pinout]].
```

**Result:** model identity is *in flash* (one PCB across the whole range — the
Alu-T → 45 km/h cross-flash is already demonstrated). You read and write exactly
what the Brose dealer tool touches, for $0 in software. Full detail: [[02-Analysis/Notes/Brose]].

### 2.2 The TCU (STM32F105) — free RDP bypass

- **[CTXz/stm32f1-picopwner](https://github.com/CTXz/stm32f1-picopwner)** — free PoC that drops STM32F1 read-out protection via the FPB/reboot exploit. Needs only a **Pi Pico (~$8)** + **ST-Link V2 clone (~$3)**.
- Dump over UART. Pinout: [[03-Hardware/MCU/STM32F103xB Pinout]].

---

## 3. Panasonic (classic) — full read, $0 software

The auth MCU is a **Renesas M37512** (8-bit, 6502-core) with **no read-out
protection** — architecturally trivially readable. This is the whole story:
Panasonic's battery auth is *cryptographically* strong (HMAC-SHA1) but *physically*
weak.

- **Read the flash** with any **TL866 / MiniPro-class universal programmer** (6502-family parts are broadly supported). Recover the HMAC key directly — no glitch, no side-channel, no dealer tool.
- **Static analysis** in free **[Ghidra](https://github.com/NationalSecurityAgency/ghidra)** (6502 module) — hunt SHA-1 constants `0x5A827999 / 0x6ED9EBA1 / 0x8F1BBCDC / 0xCA62C1D6`.

> **Dealer-equivalent outcome without any dealer:** once the key is out, you run
> a battery/charger emulator (Arduino/STM32 + HMAC-SHA1) — full third-party
> support with $0 in software. Full detail: [[02-Analysis/Notes/Panasonic]] §5/§7/§10.

---

## 4. Shimano — battery side free, drive-unit write is the $150 wall

Shimano is the split case:

### 4.1 Free (battery / charger, no bike, no dealer tool)

- **[gregyedlik/BT-E60xx](https://github.com/gregyedlik/BT-E60xx)** — free, ships recorded sessions, unlocks 1st-gen battery charge/discharge via Raspberry Pi. **$0.**
- **[palosaari/epike_bus_dump](https://github.com/palosaari/epike_bus_dump)** — free E-TUBE bus capture (RTL-SDR or scope).
- **[Chrismettal/Shimano-E-Tube](https://github.com/Chrismettal/Shimano-E-Tube)** — free E-TUBE protocol RE reference.

### 4.2 The $150 wall (drive-unit firmware write)

The **SM-PCE02** (or legacy SM-PCE1) is the dealer interface, and it's *hardware
you buy* (~$150, sold openly — no dealer account). The E-TUBE bootloader write
path is its job. **No published free flash-writer exists yet** — the protocol is
reverse-engineered but nobody has shipped a homebrew USB-UART + BPSK modulator
that writes the drive unit. This is the one remaining paid gate on Shimano.

Full detail: [[02-Analysis/Notes/Shimano]].

---

## 5. Bosch — the hard truth: nothing is free (and little is paid)

Bosch is the inverse of Brose: locked bootloader, secure boot, no public dump.
"Dealer access" means the **DiagnosticTool 3** + **Partner Portal** credential —
a wall that is *not* crossed technically at any price by public tooling.

| What's actually possible | Cost | Tool |
|---|---|---|
| Read-only CAN capture + analysis | **$0** | [rweijnen/bosch-bes3-reader](https://github.com/rweijnen/bosch-bes3-reader) · [gregyedlik/handshake](https://github.com/gregyedlik/handshake) · [P6g9YHK6/Bosch-Battery-Can-Bus](https://github.com/P6g9YHK6/Bosch-Battery-Can-Bus) |
| Charger gate bypass (5 V sense pin) | **$0 in parts** (resistor + bench PSU) | [[02-Analysis/Notes/Bosch]] §10.2 |
| Region / speed flash | ~€40 black-market (remote service) — **not free** | a dealer flashing over TeamViewer |

**The honest verdict:** Bosch dealer access is obtained **socially** (find a
dealer, or buy the remote region-flash), not technically. The $0 ceiling on
Bosch is *charging* + *read-only research*. If you want Bosch dealer-write for
free, the only theoretical route is the dongle-emulation path in
[[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — which still requires
capturing one valid credentialed session first.

---

## 6. The $0 toolchain (free equivalent of every paid dealer tool)

| Paid dealer/RE tool | What it does | Free equivalent |
|---|---|---|
| VVDI-Prog / X-Prog / UPA-USB | HCS12 secured-flash unlock | **[USBDM](https://github.com/USBDM)** + OpenOCD |
| Segger J-Link | debug + RDP | OpenOCD + ST-Link clone / Black Magic Probe |
| WinOLS | ECU map editing | **[TunerPro](http://www.tunerpro.net/)** |
| IDA Pro | disassembly | **[Ghidra](https://github.com/NationalSecurityAgency/ghidra)** / radare2 |
| SM-PCE02 ($150) | Shimano E-TUBE write | *(none yet — open gap)* |
| ChipWhisperer Pro | fault injection | ChipWhisperer-Lite / **[PicoEMP](https://github.com/newaetech/chipshouter-picoemp)** |
| DiagnosticTool 3 | Bosch dealer write | *(none — social/black-market only)* |

---

## 7. The strategic takeaway

```
       FREE dealer access (full read/write)      PARTIAL        NOT FREE
              Brose          Panasonic          Shimano          Bosch
              └── flash is physically            battery ✓      read-only + $0
                  readable, $0 tools             drive ✗ ($150)  charger bypass only
```

**The single highest-value $0 target in the vault is Brose** — published RDP
bypass (picopwner), open BDM programmer (USBDM), free map editor (TunerPro), free
disassembler (Ghidra). Every layer is $0 in software. If "dealer access for free"
is the goal, Brose is where it's already won; Panasonic is the second-easiest
(read the M37512); Shimano is free only on the battery half; Bosch has no free
dealer path and never will at the software level.

---

## 8. Related

- [[Master Playbook]] §3 — the condensed version of this matrix
- [[06-Docs/Standards/Dealer Tool & Dongle Emulation]] — the *emulate-the-dongle* alternative for Bosch/Shimano
- [[06-Docs/Standards/Dealer Access — Parameter Surface]] — what the session can actually change (and what needs firmware)
- [[06-Docs/Standards/Fault Injection & Voltage Glitching]] — when flash is RDP-locked and you must glitch
- [[06-Docs/Standards/Side-Channel Power Analysis]] — recovering keys without a dump
- [[02-Analysis/Notes/Bosch]] · [[02-Analysis/Notes/Brose]] · [[02-Analysis/Notes/Shimano]] · [[02-Analysis/Notes/Panasonic]]

## Tags

#dealer-access #free-tooling #bosch #brose #shimano #panasonic #unlock #cost-matrix #ebike-firmware
