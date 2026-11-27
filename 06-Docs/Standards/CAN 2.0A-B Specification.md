---
tags: [standard, protocol, can, communication]
protocol_name: "CAN 2.0A/B (ISO 11898)"
layer: "data-link"
date_created: "{{date}}"
---

# CAN 2.0A/B Specification (ISO 11898)

**Protocol:** Controller Area Network | **Layer:** Data-Link
**Standard:** ISO 11898-1 | **Frames:** CAN 2.0A (11-bit ID), 2.0B (29-bit extended ID)

## Overview

CAN is a multi-master, message-based serial bus used by Bosch, Brose, Shimano, VOTOL,
ASI, and Kelly e-bike systems to connect the drive unit, display, battery/BMS, and
sensors. Every node sees every frame; IDs encode priority + message meaning.

## Physical Layer (ISO 11898-2, high-speed CAN)

| Parameter | Value |
|-----------|-------|
| Signaling | Differential (CAN-H / CAN-L) |
| Termination | 120Ω at each end |
| Dominant/recessive | 0 = dominant (CAN-H high), 1 = recessive |
| Bit rates | 125k, 250k, 500k, 1M (e-bikes: 250k/500k) |
| Max nodes | 30 (practical) |

## Frame Format (CAN 2.0B — extended)

```
+------+----------+------+------+----------------+------+------+--------+-------+
| SOF  |  29-bit  | IDE  | r0   |  4-bit DLC     | 0-8B | CRC  | ACK    | EOF   |
| (1)  |  ID +    | (1)  | (1)  | (data length)  | data |(15)  | (2)    | (7)   |
|      | flags    |      |      |                |      |      |        |       |
+------+----------+------+------+----------------+------+------+--------+-------+
```

## Message ID conventions

- **Standard (11-bit)** IDs 0x000–0x7FF — used by CANopen (CiA 301) and J1939.
- **Extended (29-bit)** IDs 0x00000000–0x1FFFFFFF — used by Bosch/Shimano/Brose for
  proprietary addressing (priority + source + destination + message type encoded).

## Vendor usage in e-bikes

| Vendor | ID type | Notes |
|--------|---------|-------|
| Bosch | Extended | proprietary; drive unit = master |
| Brose | Extended | proprietary CAN, OEM-locked |
| Shimano | Extended | eTube protocol over CAN |
| VOTOL | Standard | often J1939-like, documented in VOTOL software |
| ASI | Standard/Extended | configurable via BACDoor |
| Kelly | Standard | KDS configurable |

## Reverse-engineering workflow

1. Sniff with [[Tools/Scripts/can-sniffer]] at the right bitrate.
2. Group frames by ID; map changing bytes to physical events (throttle, speed, brake).
3. Identify periodic status messages vs. event messages vs. command/response.
4. Inject test frames (`cansend`) on a bench harness to confirm function.

## Related Notes

- [[Standards/CAN FD Specification]]
- [[Standards/ISO 11898]]
- [[Tools/Scripts/can-sniffer]]
- [[MOCs/Standards]]

## Tags

#protocol #can #data-link #standard #ebike-firmware