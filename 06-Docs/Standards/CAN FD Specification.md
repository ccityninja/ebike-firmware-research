---
tags: [standard, protocol, can-fd, communication]
protocol_name: "CAN FD (ISO 11898-1:2015)"
layer: "data-link"
date_created: "{{date}}"
---

# CAN FD Specification (ISO 11898-1:2015)

**Protocol:** CAN with Flexible Data-Rate | **Layer:** Data-Link
**Standard:** ISO 11898-1:2015

## Overview

CAN FD extends classic CAN with faster data phase (up to 8 Mbit/s) and up to **64-byte**
payloads. Bosch's **Smart System** (2021+) uses CAN FD, which is why a classic CANable
adapter can't decode it — you need an FD-capable adapter.

## Key differences from classic CAN 2.0

| Feature | CAN 2.0 | CAN FD |
|---------|---------|--------|
| Max payload | 8 bytes | 64 bytes |
| Arbitration rate | up to 1 Mbit/s | up to 1 Mbit/s |
| Data rate | = arbitration | up to 8 Mbit/s |
| Frame format | fixed | FDF bit enables FD |
| CRC | 15-bit | 17/21-bit (better protection) |

## Frame format (FD)

```
+-----+----------+------+------+------+-------+---------+---------+-------+-----+-----+
| SOF |  ID+flags | IDE  | FDF  | rsvd | BRS   | ESI     | 4-bit   | 0-64B | CRC | ACK |
| (1) |          | (1)  | (1)  | (1)  | (1)   | (1)     | DLC     | data  |     |     |
+-----+----------+------+------+------+-------+---------+---------+-------+-----+-----+
FDF = FD frame indicator    BRS = bit-rate switch (data phase faster)
ESI = error state indicator
```

## e-bike relevance

- **Bosch Smart System** (Rim Magnet/2021+) — CAN FD between drive unit, battery, display.
- Sniffing requires **CANable Pro** or **PCAN-USB FD** (classic CANable sees only errors).
- Linux supports CAN FD: `sudo ip link set can0 up type can bitrate 500000 dbitrate 2000000 fd on`.

## Sniffing Bosch Smart System (FD)

```bash
sudo ip link set can0 up type can bitrate 500000 dbitrate 2000000 fd on
candump can0 -t a -e     # -e for extended IDs, FD frames show 64-byte payloads
```

## Related Notes

- [[Standards/CAN 2.0A-B Specification]]
- [[Standards/ISO 11898]]
- [[Tools/Scripts/can-sniffer]]
- [[Tools/Gadgets/usb-can-adapter]]

## Tags

#protocol #can-fd #data-link #standard #bosch #ebike-firmware