---
title: CAN Bus Hands-On Guide — Sniff, Decode, Query, Inject
type: workflow
tags: [can, workflow, hands-on, candump, cansend, dbc, uds, isotp, how-to]
date_created: "2026-12-01"
---

# 🛰️ CAN Bus Hands-On Guide

> **The full CAN workflow, in order.** You have a bike and a CANable. This note
> takes you from "what am I even looking at" through sniffing, decoding, and
> injecting frames. It assumes you've already identified the bus is CAN (not
> UART/SMBus) — if not, check [[Ways to Talk to Your Bike]] first.

---

## 0. The goal, in one line

**Find out what the bike says, in which frames, and which bytes do what** — so
you can either decode it (DBC), query it (UDS), or make it do something
(inject/replay).

---

## 1. Identify the bus & the connector

**The HIGO rule** (from the motor-side harness):

- **5-pin square "house" HIGO** → **CAN @ 250 kbps**
- **6-pin round HIGO** → UART (not CAN — different guide)

Tap the bus at the **display or battery connector** — not the motor (it's
sealed and harder to reach). → [[05-Tools/Gadgets/usb-can-adapter]]

---

## 2. Wire up the adapter

```
CANable (or PCAN) DB9              e-bike CAN harness
----------------------             -------------------
Pin 2  CAN-L  (green)   ------>    CAN-L
Pin 7  CAN-H  (yellow)  ------>    CAN-H
Pin 3  GND              ------>    GND
                                   (VCC/Ctrl, P+  — leave UNCONNECTED)
```

- **Termination:** add **120 Ω** between CAN-H and CAN-L if the bus is open
  (a bare harness). A full bike already has termination at both ends.
- **Isolation:** on a 48–52 V system, use an isolated adapter (CANable Pro /
  PCAN) so a ground fault doesn't fry your laptop.

---

## 3. Bring up the interface (Linux)

```bash
# CANable in slcan (CDC) mode:
sudo slcand -o -c -s8 /dev/ttyACM0 can0
sudo ip link set can0 up type can bitrate 250000

# or, if it enumerates as gs_usb / native CAN:
sudo ip link set can0 type can bitrate 250000
sudo ip link set can0 up
```

**Confirm it's alive:**

```bash
ip -details link show can0
# look for: state UP, bitrate 250000, no "restart-ms" climbing
```

---

## 4. Find the right bitrate (if unknown)

If you don't know the speed, scan. Correct bitrate = clean frames, no error
flooding:

```bash
for b in 125000 250000 500000 1000000; do
  sudo ip link set can0 down
  sudo ip link set can0 up type can bitrate $b
  echo "--- trying $b ---"
  timeout 2 candump can0 | head
done
```

> e-bikes are almost always **250k or 500k**. Bosch Smart System is **CAN FD**
> (needs a CANable Pro, not a plain CANable). → [[06-Docs/Standards/CAN FD Specification]]

---

## 5. Sniff the traffic

```bash
# live dump
candump can0

# with absolute timestamps + log to file
candump can0 -t a -l            # writes candump-YYYY-MM-DD_HHMMSS.log

# filter to a specific ID (e.g. 0x100–0x7FF)
candump can0,100:7FF

# interactive, color-coded (highlights changing bytes)
cansniffer can0 -c
```

**The trick:** `cansniffer -c` highlights which bytes change as you do things.
That's how you map "this byte is speed, this byte is throttle." Bench the bike
(wheel off the ground), then watch the screen while you:
- spin the pedals → watch for a changing byte (speed)
- squeeze a brake → watch for a flag byte
- change assist level → watch for a mode byte

---

## 6. Decode the frames (DBC)

Once you know which frames carry what, write a **DBC** file so the data is
human-readable. A DBC maps a CAN ID + bit layout → named signals.

```dbc
VERSION ""
NS_ :
BS_:
BU_: MOTOR DISPLAY

BO_ 256 SpeedMsg: 8 MOTOR
 SG_ VehicleSpeed : 0|16@1+ (0.1,0) [0|6553.5] "km/h" DISPLAY
```

Decode a log with `cantools`:

```bash
pip install cantools
# then:
python3 -c "import cantools; db=cantools.database.load_file('bike.dbc'); print(db.decode_message(0x100, bytes.fromhex('00fa000000000000')))"
```

> No DBC exists for proprietary Bosch/Brose/Shimano IDs — you build it yourself
> by observing changing bytes (step 5). That *is* the reverse-engineering work.

---

## 7. Actively query nodes (UDS / ISO-TP)

To *ask* the bike questions (read fault codes, read parameters, request a
security seed) instead of just listening, use UDS over ISO-TP:

```bash
pip install udsoncan can-isotp

# ISO-TP: set up the transport (example — request 0x7E0, reply 0x7E8)
sudo ip link set can0 mtu 72   # for multi-frame ISO-TP
```

Python sketch (UDS "ReadDataByIdentifier" / "SecurityAccess"):

```python
import isotp, udsoncan, udsoncan.connections as conn

tp = isotp.socket(interface='can0', tx_id=0x7E0, rx_id=0x7E8, padding=False)
stack = udsoncan.Client(conn.PythonIsoTpConnection(tp), request_timeout=2)

stack.tester_present_session()
stack.change_session(0x03)            # extended diagnostic session
stack.request_seed(0x01)             # security access — get the seed
# ... solve/derive the key, then send_key(0x01, key)
```

Full protocol → [[06-Docs/Standards/UDS (ISO 14229)]] ·
[[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]]

> ⚠️ This is where Bosch's speed-limit lives — gated behind a **UDS seed-key**.
> See [[Limits — What You Can and Can't Do]] for what's actually achievable.

---

## 8. Inject & replay frames

Once you know a frame and what it does, you can *send* it:

```bash
# send one frame (ID 0x123, 8 bytes)
cansend can0 123#DEADBEEF00000000

# request a remote frame
cansend can0 123#R8

# replay a logged session
canplayer -I candump-*.log

# generate test traffic (bench only!)
cangen can0 -g 100 -I 100 -L 8 -D i
```

**When injection works:** where the gate is known or weak (e.g. spoofing a
speed signal). **When it doesn't:** where there's a crypto handshake (Bosch
BMS challenge-response) — replaying a recorded "yes" won't pass a fresh nonce.

---

## Safety & gotchas

- **Bench the bike** (wheel off ground) before injecting anything.
- **Never `cangen` a live battery** — flooding can damage the BMS logic.
- **Right bitrate or nothing** — wrong bitrate shows error counters climbing,
  no clean frames.
- **Termination** — 120 Ω or you'll see garbage.
- **CAN FD needs CANable Pro** — plain CANable = silence on Bosch Smart System.

---

## Related

- [[Ways to Talk to Your Bike]] — the comms decision guide
- [[05-Tools/Scripts/can-sniffer]] — the full can-utils cheatsheet
- [[05-Tools/Gadgets/usb-can-adapter]] — adapter options + wiring
- [[06-Docs/Standards/CAN 2.0A-B Specification]] · [[06-Docs/Standards/CAN FD Specification]]
- [[06-Docs/Standards/UDS (ISO 14229)]] · [[06-Docs/Standards/ISO 15765 (Diagnostics on CAN)]]
- [[Limits — What You Can and Can't Do]] — what's achievable per brand

---

## Tags

#can #workflow #hands-on #candump #cansend #dbc #uds #isotp #how-to
