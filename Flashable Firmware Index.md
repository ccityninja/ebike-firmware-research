---
title: Flashable Firmware Index
type: index
tags: [firmware, flash, download, opensource, osf, osec, vesc, bbs-fw]
date_created: "2026-12-01"
---

# 📥 Flashable Firmware Index

> **What firmware can we actually flash today?** This is the concrete list —
> real, downloadable, open-source firmware with a working flash method. Not
> hypotheses, not "maybe possible." Each entry links to the download and the
> note that has the step-by-step.
>
> **Plain-English version:** these are the motors where free software already
> exists that you can load onto your bike. No reverse-engineering required.

---

## The short answer

| Motor / controller | Firmware | Can we flash it today? | Difficulty |
|---|---|---|---|
| **TSDZ2** | OSF (Open Source Firmware) | ✅ Yes | Easy |
| **Kunteng KT / BMSBattery S** | OSEC | ✅ Yes | Easy |
| **Bafang BBS02 / BBSHD** | bbs-fw / bbsxtra | ✅ Yes | Easy |
| **VESC (Vedder / Trampa / clones)** | VESC firmware | ✅ Yes | Easy |
| **Xiaomi / Ninebot scooters** | CFW (custom firmware) | ✅ Yes (via BLE app) | Easy |

Everything else in the vault (Bosch, Brose, Shimano, Yamaha, Panasonic, the
closed controllers) is **research** — the note for each says explicitly
whether a public flash path exists. The five above are the ones with a
**ready-to-flash binary today**.

---

## 1. TSDZ2 — OSF (Open Source Firmware)

**What it is:** a mature, community-maintained firmware that replaces the
stock Tongsheng TSDZ2 motor controller software. Makes the motor more
efficient, more responsive, and lets you tune assist levels, torque, and speed.

**Download (actual release binaries):**
- Main project: https://github.com/OpenSourceEBike/TSDZ2-Smart-EBike
- Maintained fork with pre-built releases (VLCD5/VLCD6/XH18 displays): https://github.com/emmebrusa/TSDZ2-Smart-EBike-1/releases
- 860C display variant: https://github.com/emmebrusa/TSDZ2-Smart-EBike-860C/releases

**How to flash it:**
- Motor: STM8S105 MCU → `stm8flash` over SWIM via ST-Link (see [[05-Tools/Workflows/TSDZ2 Firmware Flash via STLINK]])
- Display: also flashed (the display firmware and motor firmware versions must match)
- Full install walkthrough: [[02-Analysis/Notes/TSDZ2]]

**⚠️ Important:** the original TSDZ2 OSF repo is *frozen* (no longer in active
development — the maintainers moved to VESC + ESP32). The `emmebrusa` forks are
the actively-maintained ones with current releases.

---

## 2. Kunteng KT / BMSBattery S — OSEC

**What it is:** open-source firmware for the Kunteng sine-wave controllers
(the cheap generic controllers sold everywhere). Replaces the closed firmware,
lets you change throttle/PAS/brake/display behaviour, and add torque-sensor
support.

**Download:**
- Maintained fork: https://github.com/stancecoke/BMSBattery_S_controllers_firmware
- Original (casainho): https://github.com/OpenSource-EBike-firmware/BMSBattery_S_controllers_firmware
- Includes `OSEC Parameter Configurator.jar` (a GUI — no programming needed)
- BluOsec Android app (runtime tuning): https://github.com/Xnyle/bluosec-apk/raw/master/BluOsec-release.apk

**How to flash it:**
- STM8S105/S207 MCU → `stm8flash` + ST-Link (SWIM)
- Windows toolchain available (`Start_Compiling.bat`, OpenOCD launch files in-repo)
- Full note: [[02-Analysis/Notes/KT_Generic]]

---

## 3. Bafang BBS02 / BBSHD — bbs-fw / bbsxtra

**What it is:** open-source replacement firmware for the Bafang BBSHD and BBS02
mid-drive controllers. Also fixes the infamous **Error 30** fault on BBSHD.

**Download:**
- bbs-fw (multi-controller): https://github.com/danielnilsson9/bbs-fw
  - Releases: https://github.com/danielnilsson9/bbs-fw/releases
  - Flash guide: https://github.com/danielnilsson9/bbs-fw/wiki/Flash-Firmware-(BBS02-&-BBSHD)
- bbsxtra (super-charged BBSHD/BBS02): https://github.com/Eelviny/bbsxtra

**How to flash it:**
- Via the Bafang programming cable (UART) — no soldering, no ST-Link
- Full note: [[02-Analysis/Notes/Bafang]]

---

## 4. VESC — VESC firmware (Vedder)

**What it is:** the fully-open-source motor controller firmware (GPL v3) that
runs VESC, Trampa, and all VESC-compatible hardware. Complete control over the
FOC motor maths, current limits, regen, etc.

**Download:**
- Firmware source + build: https://github.com/vedderb/bldc
- **Pre-built `.bin` for every board** (the archive): https://github.com/vedderb/vesc_fw_archive
- VESC Tool (flashes + configures, bundles all firmware): https://vesc-project.com/vesc_tool
- Tool source: https://github.com/vedderb/vesc_tool

**How to flash it:**
- **Easiest:** VESC Tool → Firmware tab → upload (over USB) — no programmer
- **Or:** build from source and flash via ST-Link SWD (`make <board>_flash`)
- Full note: [[02-Analysis/Notes/VESC_Based]]

**⚠️ The `_no_hw_limits` variants** in the archive are the "unrestricted"
builds — they remove hardware current/voltage limits. They exist for bench
testing; on a bike they're how you blow up a controller or motor if you're
not careful.

---

## 5. Xiaomi / Ninebot scooters — CFW

**What it is:** community custom firmware for Xiaomi M365 and Ninebot scooters,
loaded over Bluetooth (BLE) — no cable, no programmer.

**Download:**
- Scooter hacking app / CFW repos: see [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] for the current list
- Signing is the gate: CFW must match the TEA/ECDSA signature scheme — see [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]]

**How to flash it:**
- Over BLE from a phone app
- Full note: [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]]

---

## What does NOT have a public flash path (be honest)

| Brand | Status | Why |
|---|---|---|
| **Bosch** | ❌ No public dump | Secure boot — no public firmware, no flash path. See [[02-Analysis/Notes/Bosch]] |
| **Shimano** | ⚠️ Drive write = $150 dongle | Battery side has free tooling (BT-E60xx). See [[02-Analysis/Notes/Shimano]] |
| **Brose** | ✅ but different route | No OSS firmware, but flash *is* readable/writable via BDM (USBDM). See [[02-Analysis/Notes/Brose]] |
| **Yamaha** | ✅ emulator route | See [[02-Analysis/Notes/Yamaha]] |
| **Panasonic** | ⚠️ readable, no OSS | Renesas M37512, cheap programmer reads it, but no replacement firmware exists. See [[02-Analysis/Notes/Panasonic]] |
| **Ananda** | ❌ nothing | No firmware path, no protocol. Explicitly flagged as a gap. See [[02-Analysis/Notes/Ananda]] |

---

## The tool you'll need for most of these

| Firmware | Tool needed | Cost |
|---|---|---|
| TSDZ2 OSF | ST-Link V2 clone + `stm8flash` | ~$3 |
| OSEC | ST-Link V2 clone + `stm8flash` | ~$3 |
| bbs-fw | Bafang programming cable (UART) | ~$20 |
| VESC | USB cable + VESC Tool (free) | $0 |
| Xiaomi/Ninebot | Phone + app (free) | $0 |

Full gear list and buying order: [[00-Meta/MOCs/Tools Index]] · [[00-Meta/MOCs/Hardware]]

---

## Tags

#firmware #flash #download #opensource #osf #osec #vesc #bbs-fw #tsdz2 #kunteng
