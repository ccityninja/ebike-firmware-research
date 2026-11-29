---
title: "SocketCAN + can-utils"
status: draft
tags: [tool, cheatsheet, reference, can, protocol]
tool_name: "SocketCAN + can-utils"
category: "Protocol Analysis"
platform: "Linux"
install: "sudo apt install can-utils"
docs: "https://github.com/linux-can/can-utils"
---

# SocketCAN + can-utils

**Category:** Protocol Analysis | **Platform:** Linux
**Install:** `sudo apt install can-utils`
**Docs:** https://github.com/linux-can/can-utils

SocketCAN is the Linux kernel CAN subsystem. `can-utils` provides `candump`, `cansend`,
`cansniffer`, `canplayer` and friends for sniffing and injecting CAN traffic — the core
toolset for reverse-engineering any CAN-based e-bike (Bosch, Brose, Shimano, VOTOL, ASI, Kelly).

## Quick Reference

| Task | Command |
|------|---------|
| Bring up CAN interface | `sudo ip link set can0 up type can bitrate 500000` |
| Dump all traffic | `candump can0` |
| Sniff + filter by ID | `candump can0,100:7FF` |
| Send a frame | `cansend can0 123#DEADBEEF` |
| Interactive sniff | `cansniffer can0 -c` |
| Log to file | `candump can0 -l` (writes candump-*.log) |
| Play back a log | `canplayer -I candump-*.log` |
| Generate traffic | `cangen can0 -g 100 -I 100 -L 8 -D i` |

## Common Flags

| Flag | Description |
|------|-------------|
| `-l` | Log to file (timestamped) |
| `-t a` | Absolute timestamps |
| `-e` | Extended frame format (29-bit IDs) |
| `candump can0,100:7FF` | Filter: accept IDs 0x100–0x7FF |
| `candump can0,~123` | Filter: reject ID 0x123 |
| `cansend can0 123#R8` | Request remote frame |
| `cansniffer -c` | Color-coded, highlights changing bytes |

## Wiring

```
USB-CAN adapter (e.g. CANable / PCAN-USB / USBtin)
        |
        |  CAN-H  (pin 7 on DB9 / yellow)
        +-- CAN-L  (pin 2 on DB9 / green)
        |  GND
        V
    e-bike CAN bus (often 2 wires on the battery/display harness)

# CANable (slcan) — cheap, USB CDC
sudo slcand -o -c -s8 /dev/ttyACM0 can0
sudo ip link set can0 up type can bitrate 500000
```

## Workflow Examples

### Example 1: Sniff a Bosch/Brose CAN bus

```bash
sudo ip link set can0 up type can bitrate 500000
candump can0 -t a -l &
# ride / power-cycle the bike, then
canplayer -I candump-*.log
```

### Example 2: Reverse a message — find the speed byte

```bash
cansniffer can0 -c        # watch which bytes change as speed changes
# then send test frames and observe effect (bench only, wheel off ground)
cansend can0 2A0#0000000000000000
```

### Example 3: Identify the baud rate (unknown bus)

```bash
for b in 125000 250000 500000 1000000; do
  sudo ip link set can0 up type can bitrate $b
  echo "--- $b ---"; timeout 2 candump can0 | head
done
# correct bitrate = frames appear without "RX errors" flooding
```

## Tips & Gotchas

- **Right bitrate matters.** Wrong bitrate → `ip -details link show can0` shows
  `restart-ms`/error counters climbing, no clean frames. e-bikes are usually 250k or 500k.
- **Termination:** a CAN bus needs 120Ω termination at each end. If you piggyback without
  termination and see garbage, add 120Ω between CAN-H/CAN-L.
- **Proprietary IDs:** Bosch/Shimano/Brose use custom (often 29-bit extended) IDs that don't
  match J1939/CANopen — you map them manually by observing changing bytes vs. actions.
- **`cangen` can flood a real bus** — use sparingly and only on a bench harness, never on a
  battery you care about.
- **CAN FD:** newer Bosch Smart System uses CAN FD (up to 64-byte frames); ensure your adapter
  supports FD (CANable Pro / PCAN-USB FD).

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[06-Docs/Standards/CAN 2.0A-B Specification]]
- [[06-Docs/Standards/CAN FD Specification]]
- [[05-Tools/Gadgets/usb-can-adapter]]

## Tags

#tool #can #protocol #analysis #cheatsheet
