---
title: Plain English Guide — What Can I Actually Do?
type: guide
tags: [guide, beginner, plain-english, how-to]
date_created: "2026-12-01"
---

# 🔧 Plain English Guide

> **Welcome.** This is the non-technical starting point. No jargon, no
> acronyms — just plain answers to the questions real people ask about their
> e-bikes. If a word sounds like gibberish, jump to the [[Glossary]] — it
> explains everything in one line.

---

## What do you actually want to do?

Pick the thing you're trying to do. Each one tells you the honest answer and
where to read more.

### 1. "I want my e-bike to go faster than the factory limit."

Every e-bike is sold with a speed limit built in (the "cut-off" — usually
25 km/h in Europe, 32 km/h in North America). The motor *can* go faster, it's
just being told not to. Removing that limit is called **derestricting**.

**The honest answer:** it depends entirely on what brand of motor you have.

| Your motor brand | How hard | The short version |
|---|---|---|
| **Bafang** | Easy | A cable + a settings app, ~10 minutes, no soldering |
| **TSDZ2 / KT / VESC** | Easiest | Free software already exists for these |
| **Brose / Specialized** | Moderate | Needs a cheap programming tool |
| **Shimano** | Hard | Needs a $150 dealer cable for the motor |
| **Bosch** | Very hard | Locked down — usually not worth it |

👉 Read the full breakdown: [[Master Playbook#2. Per-brand unlock — the decision tree]]

**⚠️ The truth nobody mentions:** making the motor faster is often the *easy*
part. The hard part is that faster speed wears out the gears and battery
faster, and in many countries it makes the bike legally a motorbike (needs
registration, insurance, a licence). Know that before you start.

---

### 2. "Can I use a different / cheaper / bigger battery?"

Yes — on *most* bikes. The thing that stops you is the **BMS handshake**: the
bike's electronics sometimes check "is this a genuine battery?" before letting
the motor run. Some brands enforce this, most don't.

**The honest answer:** 7 out of 8 motor brands don't care what battery you
use — they just need the right voltage. Only the big locked-down brands
(Bosch, Brose, Shimano) actually check.

👉 Read: [[06-Docs/Standards/BMS Handshake Elimination]]

---

### 3. "Can I charge with a cheaper / different charger?"

Same story as the battery. Most bikes charge fine with any charger that
matches the voltage. The locked-down brands (especially **Brose** and
**Bosch**) have a charger that sends a signal to prove it's genuine — and
there's a well-known workaround for Brose.

👉 Read: [[Master Playbook#4. BMS / charger handshake elimination]]

---

### 4. "My e-bike is broken. Can I fix it myself?"

Often yes — and this is where the guides here are most useful. The vault has
step-by-step walkthroughs for:

- Figuring out what's actually wrong
- Opening the motor/controller safely
- Reading the error codes
- Flashing (reloading) the software when it's corrupted

👉 Start here: [[Master Playbook#1. The kill-chain (every attack, in order)]]

---

### 5. "I'm just curious how these things work."

The best beginner-friendly reads, in order:

1. [[Glossary]] — learn the vocabulary first (5 minutes)
2. [[06-Docs/Standards/Motor Control Theory]] — how an e-bike motor actually works
3. [[06-Docs/Standards/CAN 2.0A-B Specification]] — how the parts talk to each other
4. [[02-Analysis/Notes/00-Index]] — the big comparison of every brand

---

## The golden rules before you touch anything

Read these. They'll save you money and keep you safe.

1. **Don't poke the battery.** The battery is a big, powerful, potentially
   dangerous thing. If you're not sure what you're doing, the battery is the
   *last* thing to open, not the first.
2. **Never connect power while soldering or probing.** Unplug, then work.
3. **Take photos before you unplug anything.** You'll thank yourself later.
4. **"Faster" wears things out.** A derestricted motor works harder — the
   gears, battery and controller are all under more stress.
5. **Check your local law.** In most places, derestricting makes the bike a
   motorbike in the eyes of the law. Know what you're signing up for.

---

## How this vault is organised (the quick tour)

Don't get lost. Here's the map:

| Folder | What's inside (plain English) |
|---|---|
| `00-Meta` | The index and "maps" that connect everything |
| `01-Firmware` | The actual software files dumped from real motors |
| `02-Analysis/Notes` | **One file per brand** — everything we know about it |
| `03-Hardware` | Pinouts and diagrams (which wire does what) |
| `04-Patches` | Ready-made fixes (speed unlock, battery mods) |
| `05-Tools` | The gadgets and software you need, and how to use them |
| `06-Docs/Standards` | How the *technology* works (CAN, BMS, etc.) |
| `06-Docs/Vendor` | Brand-by-brand plain-language guides |

---

## Where to go next

- Just landed and confused? → [[Glossary]]
- Want the big picture? → [[Master Playbook]]
- Know your brand and want answers? → [[Master Playbook#2. Per-brand unlock — the decision tree]]
- Want to actually do something? → [[00-Meta/MOCs/Tools Index]] to see what gear you need

---

## Tags

#guide #beginner #plain-english #how-to #ebike #start-here
