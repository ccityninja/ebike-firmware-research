---
tags: [workflow, standard, iso, diagnostic, can]
protocol_name: "ISO 15765 (Diagnostics on CAN)"
layer: "network + transport"
date_created: "{{date}}"
---

# ISO 15765 — Diagnostics on CAN (DoCAN)

**Standard:** ISO 15765 | **Layers:** Network + Transport

## Overview

ISO 15765 defines how diagnostic messages (UDS, [[Standards/UDS (ISO 14229)]]) are
transported over CAN — including the multi-frame segmentation needed when a UDS
request/response exceeds 8 bytes (or 64 with CAN FD).

## Parts

| Part | Scope |
|------|-------|
| ISO 15765-2 | Transport protocol + network layer services (segmentation) |
| ISO 15765-3 | UDS implementation on CAN |
| ISO 15765-4 | OBD-specific (legislated emissions diagnostics) |

## Frame types (single vs multi)

CAN payloads are 8 bytes max. UDS messages longer than 7 bytes (1 byte = PCI) are
split into **consecutive frames**:

```
Byte 0 = PCI (Protocol Control Information)

Single frame (SF):    PCI high nibble = 0, low nibble = length (0-7)
                      [0x0L][  data (L bytes) ...                    ]

First frame (FF):     PCI high nibble = 1, low nibble = length (12-bit, upper)
                      [0x1L][ len_hi ][ 4 bytes data ...            ]

Consecutive (CF):     PCI high nibble = 2, low nibble = sequence (1-15, wraps)
                      [0x2S][ 7 bytes data ...                      ]

Flow control (FC):    PCI high nibble = 3
                      [0x30][ BS ][ STmin ]   (clear-to-send)
```

## e-bike relevance

Bosch and Brose dealer tools speak UDS over ISO 15765-2 CAN transport. When you
sniff a firmware flash session you'll see 0x1x first-frames followed by 0x2x
consecutive-frame bursts — reassemble these to reconstruct the transferred payload.

## Reassembly (Python)

```python
def reassemble(frames):
    buf = b""; expected = None; seq = 0
    for pci, payload in frames:
        t = pci >> 4
        if t == 0:                     # single frame
            return payload[:pci & 0x0F]
        if t == 1:                     # first frame
            length = ((pci & 0x0F) << 8) | payload[0]
            buf = payload[1:]; expected = length; seq = 1
        elif t == 2 and expected:      # consecutive
            buf += payload; seq = (seq + 1) & 0x0F
            if len(buf) >= expected:
                return buf[:expected]
    return buf
```

## Related Notes

- [[Standards/UDS (ISO 14229)]]
- [[Standards/ISO 11898]]
- [[Standards/CAN 2.0A-B Specification]]

## Tags

#standard #iso #diagnostic #can #uds #ebike-firmware
