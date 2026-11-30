---
title: Hacks & Mods — Plain-Language Walkthroughs
type: guide
tags: [hacks, mods, speed-unlock, derestrict, bms, handshake, charger, battery, plain-english, beginner, walkthrough]
date_created: "2026-12-01"
---

# 🔓 Hacks & Mods — Plain-Language Walkthroughs

> **The "how do I actually do it" guide, written for anyone.** Three kinds of
> mod, each broken down brand by brand, in ordinary words. No reverse-engineering
> jargon — just *what you want → what you need → what you do*.
>
> **Before anything:** read the safety note at the bottom. Some of this makes a
> bike illegal on public roads and some of it is genuinely dangerous around
> batteries. Know before you do.

---

# Part 1 — Speed Unlocks (making it go faster)

## The idea, in one sentence

Every e-bike has a **speed limit** built in — the motor cuts assist above
~25 km/h (Europe) or ~32 km/h (North America). The motor *can* go faster; it's
just told not to. **"Unlocking" = removing or raising that limit.**

The limit lives in different places depending on the brand — a setting, a
config file, or a locked chunk of code. That's what makes some brands easy and
some hard.

---

## The easy ones (no special skills needed)

### ✅ Bafang (BBS02 / BBSHD) — ★★

**What you need:** a "programming cable" (~$20, plugs into the display port)
and free software on a laptop.

**What you do:**
1. Buy a Bafang programming cable (USB one end, bike plug the other).
2. Install the free **Bafang Config Tool** (or the Android app).
3. Plug in, power the bike, connect.
4. Find the **"Speed Limit"** field — set it to 100% or "unlimited."
5. Optionally raise the **"Current Limit"** (more power) and change assist levels.
6. Save. Done.

**No soldering, no opening anything.** Just a cable and settings.

> Full detail + the bbs-fw open-source firmware route: [[02-Analysis/Notes/Bafang]] · [[Flashable Firmware Index]]

---

### ✅ VESC-based — ★

**What you need:** a USB cable and the free **VESC Tool** app.

**What you do:**
1. Open VESC Tool, connect the controller over USB.
2. Find **"Max Speed"** / **"Speed Limit"** — set it higher (or off).
3. Write the config. Done.

It's literally a settings field. VESC is fully open. → [[02-Analysis/Notes/VESC_Based]]

---

### ✅ TSDZ2 / KT (Kunteng) — ★★

**What you need:** a ~$3 ST-Link programmer + free open-source firmware (OSF/OSEC).

**What you do:**
1. Flash the open-source firmware (OSF for TSDZ2, OSEC for KT) — see [[First Flashing Session — TSDZ2]].
2. Once on open firmware, the speed limit is just a **config setting** you change in the app/menu.
3. Done.

> The catch: the original TSDZ2 OSF project is frozen — use the maintained
> forks. → [[Flashable Firmware Index]]

---

## The "config-only" ones (change a setting, not the code)

### ⚠️ VOTOL / Kelly / ASI — ★★

**What you need:** the free tuning software for your controller + a serial cable.

**What you do:** open the software, connect, change the **speed/current limit**
values, save. No firmware flashing — it's just parameters. → [[02-Analysis/Notes/VOTOL]] · [[02-Analysis/Notes/Kelly]] · [[02-Analysis/Notes/ASI_Accel]]

---

### ⚠️ Phaserunner — ★★ (but two places to change)

**What you need:** free **Phaserunner Suite** software + the serial cable.

**What you do:** the gotcha here is there are **two** limits — the CA3 display
**and** the controller. You must raise **both** or you're still capped. →
[[02-Analysis/Notes/Phaserunner]]

---

## The hard ones (locked-down OEM systems)

### ⚠️ Brose / Specialized — ★★★

**What you need:** a programmer tool (USBDM, ~cheap) and a bit of patience.

**What you do:**
1. Read the controller's flash chip (16-bit Freescale MCU).
2. Find the speed-limit map (it's in the flash, readable with free map-editing tools).
3. Change the limit, write it back.

The *only* major platform where a full firmware dump + rewrite has been
publicly demonstrated. → [[02-Analysis/Notes/Brose]]

---

### ⚠️ Yamaha — ★★★

**What you need:** an emulator setup (the dealer handshake has been solved by emulation).

**What you do:** use the emulator route to talk to the motor, then change the
limit. → [[02-Analysis/Notes/Yamaha]]

---

### ⚠️ Shimano — ★★★★

**What you need:** the ~$150 dealer dongle (SM-PCE02) for the drive unit.

**What you do:** the drive unit *write* requires the dealer hardware — there's
no free path yet. The **battery side** is free (open tooling exists), but the
motor speed-limit isn't easily touched without the dongle. → [[02-Analysis/Notes/Shimano]]

---

### ❌ Bosch — ★★★★★ (usually not worth it)

**What you need:** dealer tool access — the speed limit is gated behind a
**security seed-key** you can't simply guess.

**The honest answer:** the *working* "unlock" at scale is the official
region-profile change through the dealer tool (the same thing a shop does).
There's no easy free hack. → [[02-Analysis/Notes/Bosch]]

---

### ❌ Ananda — ★★★★★ (nothing public yet)

No open-source firmware, no published method. You can only *spoof* the speed
signal, not truly unlock it. → [[02-Analysis/Notes/Ananda]]

---

# Part 2 — BMS / Battery & Charger Handshake (using different parts)

## The idea, in one sentence

Lots of bikes check "is this a **genuine** battery/charger?" before they'll
run or charge. **"Bypassing the handshake" = making the bike accept a
third-party battery or charger.**

The key insight: the **charger** side is almost always breakable. The
**battery-to-motor** side is the hard part on locked brands. → full technical
detail: [[06-Docs/Standards/BMS Handshake Elimination]]

---

## Brand by brand — the easiest path

| Brand | Can I use another battery? | Easiest way | Difficulty |
|---|---|---|---|
| **TSDZ2 / KT / VESC** | ✅ Yes, freely | Just wire a pack of the right voltage (no handshake at all) | ★ |
| **Bafang** | ✅ Yes | Battery "handshake" is plain text — spoof it or use an emulator | ★★ |
| **VOTOL / Kelly / ASI** | ✅ Yes | Turn OFF "CAN BMS" in the config → voltage-only | ★★ |
| **Yamaha (old 3-pin)** | ✅ Yes | Working open emulator exists | ★★ |
| **Panasonic (classic)** | ⚠️ With work | Dump the chip → recover the key → emulate | ★★★★ |
| **Bosch** | ❌ Hardest | No published battery bypass (unsolved crypto) — but the **charger** is bypassable | ★★★★ |
| **Shimano** | ✅ Battery side | Battery side is free; motor side needs the dongle | ★★★ |
| **Brose** | ⚠️ With work | Keep the BMS board, swap in new cells (transplant) | ★★★★ |

---

## The three plain-language tricks

### Trick 1 — "Just wire it" (the no-handshake bikes)

If the battery connector has only **two fat wires** (B+ and B−, no thin data
wire), there's **no handshake at all**. Wire any pack of the right voltage and
it works. This is TSDZ2, KT, VESC, and most aftermarket controllers.

**Check it yourself:** look at the battery connector. 2 pins = free. 3+ pins
(with a skinny data line) = there's a lock.

### Trick 2 — "Pretend to be a real battery" (spoof/emulate)

For bikes *with* a handshake but a **plain-text** one (Bafang, old Yamaha),
you put a tiny $5 computer (Arduino/ESP32) on the wire that answers "yes I'm a
real battery." There are even ready-made emulators for Bafang you can load.

### Trick 3 — "Change the charger's mind" (the 5 V sense-pin trick)

This is the famous easy win, especially on **Bosch**. Some chargers/batteries
have a small **"sense" wire** that proves the charger is genuine. Bypass it
and a cheap dumb charger works. Look for an extra thin wire separate from the
main power — that's the bypass point.

### Trick 4 — "Keep the brain, new cells" (BMS transplant)

On **Brose** and similar, the battery's *electronics* (the BMS board) are the
thing that authenticates. So: keep the board, but put **new battery cells**
behind it. The bike still sees its "genuine" BMS — but you've got a fresh,
bigger pack.

---

# Part 3 — Other Hacks Worth Knowing

## Error-code clearing / fault reset

Most bikes latch a fault code and refuse to run. Clearing it often just means
a specific button combo or a reset command — per-brand detail in the notes.

## Firmware flashing (load free/open software)

The full list of what you can actually flash is in [[Flashable Firmware Index]] —
OSF for TSDZ2, OSEC for KT, bbs-fw for Bafang, VESC firmware, and scooter CFW.

## Throttle & assist tuning

Beyond speed: change **how aggressive** the motor is, add a throttle where
there wasn't one, adjust torque-sensor feel. Easy on Bafang/VESC/KT; locked on
Bosch/Shimano.

## Reading battery data / diagnostics

Talk to the battery to read voltage, charge cycles, health — free on SMBus/SBS
batteries ([[06-Docs/Standards/Smart Battery System (SBS)]]), and on most
controllers via CAN/UART.

---

## ⚠️ The safety & legal note (read this)

1. **Speed unlocking makes it a motorbike in most countries** — registration,
   insurance, licence, and a helmet. It's also usually *illegal on public
   roads*. This guide documents the *technique*; it doesn't endorse on-road use.
2. **Battery work is dangerous.** A 48 V pack can dump hundreds of amps — that
   welds metal, starts fires, and can seriously hurt you. If you're not sure,
   **don't open the battery.**
3. **Bypassing the battery's safety board removes protection.** Always add a
   fuse and a proper BMS somewhere in the path.
4. **Li-ion and LiFePO4 batteries need different chargers.** Mix them up and
   you overcharge — that's a fire risk.
5. **Flashing wrong firmware can "brick" (permanently break) the motor.** Always
   dump the original first (see [[First Flashing Session — TSDZ2]]).

---

## Where to go from here

- [[Ways to Talk to Your Bike]] — figure out which wire/port to use
- [[Limits — What You Can and Can't Do]] — the per-brand reality check
- [[Flashable Firmware Index]] — the actual firmware downloads
- [[Plain English Guide]] — the gentle intro
- [[Glossary]] — every term in one line

---

## Tags

#hacks #mods #speed-unlock #derestrict #bms #handshake #charger #battery #plain-english #beginner #walkthrough
