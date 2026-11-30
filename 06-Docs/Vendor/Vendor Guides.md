---
title: Vendor Guides — Pick Your Brand
type: index
tags: [vendor, guide, plain-english, index]
date_created: "2026-12-01"
---

# 🚲 Vendor Guides — "What brand is my bike, and what can I do?"

> This is the **plain-language** map to every brand. Pick your motor, get the
> one-line answer, then jump to the full note (which has the step-by-step and
> all the technical detail).

---

## First: figure out what brand you have

Look at the motor (the thing the pedals/crank attach to). The brand name is
usually printed right on it — **Bafang**, **Bosch**, **Shimano**, **Yamaha**,
**Brose**, **Panasonic**, **Tongsheng**, **Ananda** etc.

Can't find it? Check:
- The **display** brand on the handlebars (often a different brand than the motor)
- The **battery** label
- The bike's manual or the shop you bought it from

---

## The quick answer, brand by brand

| Brand | "Can I unlock / flash it?" | One-line answer | Full note |
|---|---|---|---|
| **Bafang** | ✅ Yes (easy) | Programming cable + free app, no soldering | [[02-Analysis/Notes/Bafang]] |
| **TSDZ2 (Tongsheng)** | ✅ Yes (easiest) | Free open-source firmware exists | [[02-Analysis/Notes/TSDZ2]] |
| **KT / generic** | ✅ Yes (easy) | Free open-source firmware (OSEC) | [[02-Analysis/Notes/KT_Generic]] |
| **VESC-based** | ✅ Yes (fully open) | Free tool, full control | [[02-Analysis/Notes/VESC_Based]] |
| **VOTOL / Kelly / ASI** | ⚠️ Config only | Tune settings, no custom firmware | [[02-Analysis/Notes/VOTOL]] · [[02-Analysis/Notes/Kelly]] · [[02-Analysis/Notes/ASI_Accel]] |
| **Phaserunner** | ⚠️ Config only | Free Suite software, two-layer limit | [[02-Analysis/Notes/Phaserunner]] |
| **Brose / Specialized** | ✅ Yes (moderate) | Read flash with a cheap programmer | [[02-Analysis/Notes/Brose]] |
| **Yamaha** | ✅ Yes | Emulator route works | [[02-Analysis/Notes/Yamaha]] |
| **Panasonic** | ⚠️ Readable only | Read the software, no replacement yet | [[02-Analysis/Notes/Panasonic]] |
| **Shimano** | ⚠️ Partial | Battery side free; motor needs $150 cable | [[02-Analysis/Notes/Shimano]] |
| **Bosch** | ❌ Hardest | Locked down, usually not worth it | [[02-Analysis/Notes/Bosch]] |
| **Ananda** | ❌ Nothing yet | No public path exists | [[02-Analysis/Notes/Ananda]] |
| **Xiaomi / Ninebot** *(scooters)* | ✅ Yes (BLE app) | Custom firmware over Bluetooth | [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] |

---

## "I just want to go faster" — the honest ranking

**Easiest → hardest:**

1. **VESC** — flip a setting, done.
2. **TSDZ2 / KT** — flash free firmware, done.
3. **Bafang** — programming cable + app, ~10 min.
4. **VOTOL / Kelly / ASI / Phaserunner** — change a config value over serial.
5. **Brose / Yamaha / Panasonic** — needs a programmer tool and some reading.
6. **Shimano** — needs a $150 dealer cable (or battery-only workaround).
7. **Bosch** — effectively locked; not worth it for most people.

---

## The safety + legality reminder

Before you flash anything:

- **Speed derestriction wears out** the motor, gears, battery and controller faster.
- **In most countries**, a derestricted e-bike legally becomes a motorbike
  (registration, insurance, licence). Know what you're signing up for.
- **Flashing wrong firmware can "brick"** (permanently break) the motor —
  always use the firmware that matches your exact model.

👉 Full plain-English intro: [[Plain English Guide]] · [[Glossary]]

---

## Tags

#vendor #guide #plain-english #index #which-brand
