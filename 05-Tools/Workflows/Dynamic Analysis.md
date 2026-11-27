---
tags: [workflow, dynamic-analysis, gdb, openocd, can, sniffing]
date_created: "{{date}}"
---

# Workflow — Dynamic Analysis (GDB / OpenOCD / CAN sniffing)

**Goal:** Observe the running firmware to confirm the static analysis, capture live
protocol traffic, and validate patches.

## Step 1 — Attach a debugger (if SWD/JTAG open)

```bash
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg &   # GDB server :3333
arm-none-eabi-gdb firmware.elf
(gdb) target remote :3333
(gdb) monitor reset halt
(gdb) break *0x0800xxxx              # breakpoint on the handler of interest
(gdb) continue
(gdb) info registers                 # inspect state at the breakpoint
(gdb) x/32bx $sp                     # stack dump
```

- Set breakpoints on the speed-limit compare and the BMS handshake response to
  confirm the code path and read the live values (seed, computed key, speed).

## Step 2 — Live protocol capture

- **CAN:** [[Tools/Scripts/can-sniffer]] — `candump` while riding/bench-testing.
  Map changing bytes to physical events.
- **UART:** [[Tools/Gadgets/logic-analyzer]] + sigrok decode at the correct baud
  ([[Tools/Scripts/uart-baud-detector]]).
- **SMBus/I2C (BMS):** [[Tools/Scripts/bms-smbus-decoder]] / [[Tools/Gadgets/bus-pirate]].

## Step 3 — Inject and observe (fuzzing)

- **CAN:** `cansend can0 <id>#<data>` with candidate frames to confirm message
  meaning (bench only, wheel off ground, battery disconnected from anything you
  care about).
- **UART:** replay captured packets with altered bytes; watch for ACK/NAK and
  behavioral changes.

## Step 4 — Validate a patch live

1. Flash the patched image ([[Workflows/Firmware Extraction]]).
2. Bench-test: confirm the speed limit is gone / throttle map changed / BMS
   handshake bypassed.
3. Re-capture protocol traffic to confirm no checksum/CRC boot failure.

## Pitfalls

- **Glitching a live pack** (voltage/fault injection) can brick the BMS or drive
  unit — do it on a bench unit, not your daily rider.
- **`cangen` floods the bus** — use sparingly; never against a battery in situ.
- **RDP-locked chips** can't be debugged via SWD without first glitching/unlocking
  (destructive). Fall back to black-box protocol RE.

## Related

- [[Workflows/Static Analysis]]
- [[Tools/Gadgets/OpenOCD]]
- [[Tools/Scripts/can-sniffer]]

## Tags

#workflow #dynamic-analysis #gdb #openocd #can #ebike-firmware
