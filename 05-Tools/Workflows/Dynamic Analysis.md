---
title: "Workflow — Dynamic Analysis (GDB / OpenOCD / CAN sniffing)"
status: draft
tags: [workflow, dynamic-analysis, gdb, openocd, can, sniffing]
date_created: "2026-11-28"
related:
  - "[[05-Tools/Workflows/Static Analysis]]"
  - "[[05-Tools/Workflows/Firmware Extraction]]"
  - "[[05-Tools/Gadgets/OpenOCD]]"
  - "[[05-Tools/Scripts/can-sniffer]]"
---

# Workflow — Dynamic Analysis (GDB / OpenOCD / CAN sniffing)

**Goal:** Observe the running firmware to confirm the static analysis, capture live protocol traffic, and validate patches.

> **The method in one sentence.** Attach a debugger if the SWD/JTAG is open and set breakpoints on the suspected code, otherwise fall back to black-box: capture the live bus traffic, inject test frames, and correlate byte changes to physical events.

---

## Step 1 — Attach a debugger (if SWD/JTAG is open)

```bash
# Start the GDB server
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg &
#    Info : Listening on port 3333 for gdb connections

# Attach
arm-none-eabi-gdb firmware.elf
(gdb) target remote :3333
(gdb) monitor reset halt          # hold the core (also stops a watchdog)
(gdb) break *0x0800xxxx           # breakpoint on the handler of interest
(gdb) continue
(gdb) info registers              # inspect state at the breakpoint
(gdb) x/32bx $sp                  # stack dump — shows the call chain
(gdb) monitor reset run           # let it go
```

**What to breakpoint, mapped to the goals:**

| Goal | Breakpoint on |
|---|---|
| Speed limiter | the `CMP` against the speed constant (from [[05-Tools/Workflows/Static Analysis]] §3) |
| BMS handshake | the challenge-read / response-write routine — read the live seed and computed key |
| Throttle map | the ADC throttle handler — read the raw vs mapped value |

**The `monitor reset halt` + `continue` flow** is the key discipline: halt the core *before* it runs so you can set breakpoints without racing the boot, and use `x/32bx $sp` to reconstruct the call chain when you land somewhere unexpected.

---

## Step 2 — Live protocol capture (the black-box path)

When SWD is locked (Bosch/Brose/RDP), this is the *only* path — and it works:

- **CAN:** [[05-Tools/Scripts/can-sniffer]] — `candump -tz -e can0` while bench-testing. Map changing bytes to physical events (throttle → speed byte climbs; brake → regen flag).
- **UART:** [[05-Tools/Gadgets/logic-analyzer]] + sigrok at the correct baud (detect it with [[05-Tools/Scripts/uart-baud-detector]]).
- **SMBus/I²C (BMS):** [[05-Tools/Scripts/bms-smbus-decoder]] / [[05-Tools/Gadgets/bus-pirate]].

**The one-change-at-a-time discipline** is what makes captures useful: baseline → change exactly one thing (assist level, wheel size, throttle) → re-capture → diff. Any frame that changed is *related* to that thing. See [[02-Analysis/Notes/Ananda]] §7.2 for the worked procedure.

---

## Step 3 — Inject and observe (fuzzing)

- **CAN:** `cansend can0 <id>#<data>` with candidate frames to confirm meaning. **Bench only** — wheel off the ground, and never against a battery in situ (a malformed frame can trip a BMS protection FET).
- **UART:** replay captured packets with altered bytes; watch for ACK/NAK and behavioural change.
- **The confirmation test:** a candidate frame that *reliably* produces the expected response (a speed echo, an enable, a fault clear) is confirmed. A frame that does nothing is either wrong or inert — don't guess which.

```bash
# Example: confirm a suspected assist-level frame on a bench rig
cansend can0 18FF01E8#0300000000000000   # assist level 3, extended ID
candump can0 -n 5                         # watch the controller's echo/status
```

---

## Step 4 — Validate a patch live

1. Flash the patched image ([[05-Tools/Workflows/Firmware Extraction]] tools).
2. **Bench-test** the specific change:
   - Speed limiter → confirm the cut no longer engages at the old speed,
   - Throttle map → confirm the new curve,
   - BMS bypass → confirm the drive unit / charger accepts the (now-open) handshake.
3. **Re-capture protocol traffic** and confirm no checksum/CRC boot failure (the unit should come up clean, no reset loop).

**Validate one patch at a time.** If you change three things and it bricks, you can't tell which one did it. Flash → test → confirm → next.

---

## Pitfalls

- **Glitching a live pack** (voltage/fault injection) can brick the BMS or drive unit — do it on a bench unit, not your daily rider.
- **`cangen` floods the bus** — use sparingly, never against a battery in situ. Deliberate single frames via `cansend` are almost always the right tool.
- **RDP-locked chips can't be debugged via SWD** without first glitching/unlocking (destructive). Fall back to black-box protocol RE (Step 2) — it's not a consolation prize, it's often *faster* than fighting the protection.
- **A watchdog resets mid-debug** — that's the symptom of not holding `reset halt` long enough, or the bootloader's watchdog firing. `monitor reset halt` and break early.
- **"It works on the bench but not on the bike"** — the bench rig may be missing a live input (a real load, a real sensor). Validate against the *real* signal where the patch touches it.

---

## Related

- [[05-Tools/Workflows/Static Analysis]] — the analysis this confirms
- [[05-Tools/Workflows/Firmware Extraction]] — get the image to flash
- [[05-Tools/Gadgets/OpenOCD]] — the GDB server
- [[05-Tools/Scripts/can-sniffer]] — live CAN capture
- [[05-Tools/Workflows/BMS Protocol Reverse Engineering]] — the black-box handshake path

## Tags

#workflow #dynamic-analysis #gdb #openocd #can #ebike-firmware
