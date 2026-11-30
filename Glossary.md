---
title: Glossary — Decoding the Jargon
type: glossary
tags: [glossary, beginner, plain-english]
date_created: "2026-12-01"
---

# 📖 Glossary — What Do All These Words Mean?

> Every scary word in this vault, explained in one plain sentence. If a note
> throws an acronym at you, come back here. Arranged roughly in the order
> you'll meet them.

---

## The basics

| Term | Plain English |
|---|---|
| **e-bike** | An electric bicycle — a normal bike with a motor and battery added. |
| **Motor** | The thing that spins the wheel/crank for you. |
| **Controller** | The small computer that decides how much power to send to the motor. |
| **Battery** | The big power pack. |
| **BMS** | *Battery Management System* — the circuit inside the battery that keeps it safe and talks to the bike. |
| **Display** | The screen on the handlebars. On many bikes it's actually a little computer that *controls* things, not just shows them. |

---

## The software words

| Term | Plain English |
|---|---|
| **Firmware** | The software that lives *inside* the motor controller/display. It's what you're changing when you "flash." |
| **Flashing** | Copying new software onto the controller/display (like reinstalling the OS on a phone). |
| **Dump** | Copying the software *off* a chip so you can look at it. |
| **Derestrict / speed unlock** | Removing the factory speed limit so the motor helps above the legal cut-off. |
| **OSF / OSEC / CFW** | *Open Source Firmware / Open Source E-bike Controller / Custom Firmware* — free, community-written replacement software. |
| **Stock firmware** | The original software that came with the bike. |
| **Bootloader** | The tiny program that runs first and decides what software to load. |

---

## The hardware / electronics words

| Term | Plain English |
|---|---|
| **MCU** | *Microcontroller* — the actual chip that runs the firmware (think: the brain). |
| **STM8 / STM32 / STC15 / nRF52** | Different *families* of brain chips from different makers. Knowing which one your bike has tells you how to talk to it. |
| **SWD / SWIM / JTAG / BDM** | Different ways to *physically* plug into a chip to read or write its software. Like different-shaped USB ports. |
| **ST-Link** | A cheap tool (~$3) that lets you plug into STM8/STM32 chips via SWD/SWIM. |
| **RDP / Read Protection** | A "lock" on the chip that stops you reading its software out. Some chips have it, some don't. |
| **Pinout** | A diagram of which wire/pin does what. |

---

## The communication words

| Term | Plain English |
|---|---|
| **CAN** | *Controller Area Network* — a standard way the parts of the bike talk to each other over wires. |
| **UART / serial** | An older, simpler way to talk to a chip over two wires (TX/RX). Common on displays and cheap controllers. |
| **SMBus / I2C** | Another wiring talk-protocol, used a lot by batteries and chargers. |
| **BLE** | *Bluetooth Low Energy* — the wireless way scooters and some bikes talk to a phone app. |
| **UDS / ISO-TP** | Standard "diagnostic" languages used over CAN — what a dealer tool speaks to talk to a locked motor. |
| **Frame / packet** | One message sent over the wire. |

---

## The hacking words

| Term | Plain English |
|---|---|
| **Reverse engineering (RE)** | Figuring out how something works by taking it apart (in software or hardware). |
| **Handshake** | The "are you genuine?" exchange the bike does with the battery/charger. Bypassing it = using third-party parts. |
| **Spoof / replay** | Pretending to be a genuine part, or re-sending a recorded "yes" message. |
| **Fault injection / glitching** | Zapping a chip with a voltage/clock pulse to make it skip a security check. |
| **Side-channel analysis** | Measuring power use/EM waves while a chip works to leak its secrets. |
| **TEA / ECDSA** | Two kinds of *signing* — maths that proves "this software is genuine." The lock on scooters. |

---

## The "how hard is this" scale

You'll see star ratings like ★★★★ everywhere. Here's what they mean:

| Stars | Meaning |
|---|---|
| ★ | Easy — plug in, press a button, done |
| ★★ | Easy-ish — needs a cheap cable and a guide |
| ★★★ | Moderate — needs a programmer tool and some reading |
| ★★★★ | Hard — locked down, needs special gear or real RE work |
| ★★★★★ | Very hard — no public route exists (yet) |

---

## Where to go next

- [[Plain English Guide]] — the non-technical starting point
- [[Master Playbook]] — the big picture (still technical, but links down)
- [[Flashable Firmware Index]] — what we can actually flash today

---

## Tags

#glossary #beginner #plain-english #jargon #reference
