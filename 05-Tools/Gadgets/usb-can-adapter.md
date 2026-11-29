---
title: "USB-CAN Adapter"
status: draft
tags: [tool, gadget, can, hardware]
tool_name: "USB-CAN Adapter"
category: "Protocol Analysis Hardware"
platform: "Cross-platform"
install: "canable: sudo slcand -o -c -s8 /dev/ttyACM0 can0"
docs: "https://canable.io/"
---

# USB-CAN Adapter

**Category:** Protocol Analysis Hardware | **Platform:** Cross-platform
**Docs:** https://canable.io/

A USB-CAN adapter bridges a PC to a CAN bus. Essential for sniffing Bosch/Brose/Shimano/
VOTOL/ASI CAN traffic and injecting frames. Options at three price points:

| Adapter | Price | Notes |
|---------|-------|-------|
| **CANable (slcan firmware)** | ~$20 | open-source, USB CDC, perfect with `slcand` on Linux |
| **CANable Pro** | ~$60 | adds CAN FD (Bosch Smart System), isolated |
| **PCAN-USB / PCAN-USB FD** | ~$250 | industry standard, `peak-linux-driver`, best software support |
| **USBtin** | ~$30 | slcan, simple |
| **Arduino + MCP2515** | ~$8 | DIY, CAN at 250k/500k via SPI |

## Quick Reference

```bash
# CANable (slcan firmware) — Linux
sudo slcand -o -c -s8 /dev/ttyACM0 can0
sudo ip link set can0 up type can bitrate 500000
candump can0

# PCAN (peak driver)
sudo modprobe peak_usb
sudo ip link set can0 up type can bitrate 500000
candump can0
```

## Wiring to an e-bike harness

```
USB-CAN adapter (DB9)          e-bike CAN harness
--------------------           ------------------
Pin 2  CAN-L  (green)  ------  CAN-L
Pin 7  CAN-H  (yellow) ------  CAN-H
Pin 3  GND             ------  GND

# Bosch/Brose/Shimano often route CAN on the display or battery connector.
# Tap it there, NOT at the motor (harder to reach and sealed).
```

## Tips & Gotchas

- **Termination:** add 120Ω if the bus is open (most standalone harnesses need it;
  a full bike already has termination at both ends).
- **CAN FD:** Bosch Smart System (2021+) uses CAN FD — a plain CANable can't decode it;
  use CANable Pro or PCAN-USB FD.
- **Isolation:** on a 52V system, use an isolated adapter (CANable Pro / PCAN) so a
  ground fault doesn't fry your laptop.
- **Baud scan** if unknown: try 125k/250k/500k/1M and watch for clean frames.

## Related Notes

- [[05-Tools/Scripts/can-sniffer]]
- [[06-Docs/Standards/CAN 2.0A-B Specification]]
- [[06-Docs/Standards/CAN FD Specification]]

## Tags

#tool #can #hardware #gadget #cheatsheet
