---
title: "ISO 15765 — Diagnostics on CAN (DoCAN)"
status: reference
tags: [workflow, standard, iso, diagnostic, can, iso-tp, transport]
protocol_name: "ISO 15765 (Diagnostics on CAN)"
layer: "network + transport"
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/UDS (ISO 14229)]]"
  - "[[06-Docs/Standards/ISO 11898]]"
  - "[[06-Docs/Standards/CAN 2.0A-B Specification]]"
---

# ISO 15765 — Diagnostics on CAN (DoCAN)

**Standard:** ISO 15765 | **Layers:** Network + Transport (ISO-TP)
**The segmentation layer under UDS**

> **Why this matters.** UDS messages don't fit in one 8-byte CAN frame. ISO 15765-2 (aka **ISO-TP**) is the transport that segments a long UDS message into multiple CAN frames and reassembles them. When you sniff a Bosch/Brose firmware flash, you'll see a `0x1x` first-frame followed by a burst of `0x2x` consecutive frames — reassembling those is how you reconstruct the firmware transfer. **This is the layer you must decode to understand any dealer-tool flashing session.**

---

## 1. Parts of the standard

| Part | Scope |
|---|---|
| ISO 15765-2 | **Transport protocol + network layer** (segmentation, flow control) |
| ISO 15765-3 | UDS implementation on CAN |
| ISO 15765-4 | OBD (legislated emissions diagnostics) — not e-bike relevant |

---

## 2. Frame types (the PCI nibble)

CAN payloads are 8 bytes max. Byte 0 of each frame is the **PCI** (Protocol Control Information). Its high nibble says what kind of frame it is:

```
Byte 0 = PCI

Single frame (SF):     0x0L  [ L data bytes ... ]               L = length (0–7)
First frame (FF):      0x1L  [ len_hi ][ 4 data bytes ]         12-bit length = (L<<8)|len_hi
Consecutive frame (CF): 0x2S  [ 7 data bytes ]                   S = sequence 1–15, wraps 0
Flow control (FC):     0x3X  [ BS ][ STmin ]                     X = 0 clear, 1 wait, 2 overflow
```

- **SF** carries the whole message when it's ≤ 7 bytes.
- **FF** is the first frame of a long message — it carries the *total* length (12 bits) + the first 4 bytes.
- **CF** carries 7 data bytes each, sequence number incrementing (1–15, wraps to 0).
- **FC** is the receiver's "clear to send" — `0x30 BS STmin` tells the sender the block size and min separation.

---

## 3. The full exchange (a flash transfer, frame by frame)

```
Sender (tester)                       Receiver (ECU)
  │── FF: 0x1x len_hi + 4 bytes ─────►│   (announce a long message)
  │◄─ FC: 0x30 00 0A ─────────────────│   (clear to send: send all blocks, 10 ms min gap)
  │── CF: 0x21 + 7 bytes ────────────►│
  │── CF: 0x22 + 7 bytes ────────────►│
  │── CF: 0x23 + 7 bytes ────────────►│   ... until length is exhausted
  │── (receiver may re-send FC) ─────►│
```

**The two parameters that matter:**
- **BS (block size)** — how many consecutive frames before the receiver sends another FC. `0` = send everything (no more FC needed).
- **STmin (minimum separation time)** — min delay between consecutive frames, in ms (or 0x7x = 100 µs units). A strict ECU enforces this; blast frames too fast and it drops them.

---

## 4. Reassembly (Python, with sequence check)

```python
def reassemble(frames):
    buf = b""; expected = None; seq = 0
    for pci, payload in frames:
        t = pci >> 4
        if t == 0:                        # single frame
            return payload[:pci & 0x0F]
        if t == 1:                        # first frame
            length = ((pci & 0x0F) << 8) | payload[0]
            buf = payload[1:]; expected = length; seq = 1
        elif t == 2 and expected:         # consecutive frame
            if (pci & 0x0F) != seq:       # sequence gap → lost frame
                raise ValueError(f"gap: expected {seq}, got {pci & 0x0F}")
            buf += payload; seq = (seq + 1) & 0x0F
            if len(buf) >= expected:
                return buf[:expected]
    return buf
```

The **sequence-gap check** is the important addition over a naive reassembler — a dropped CF frame produces silently-truncated data if you don't catch the sequence jump.

---

## 5. e-bike relevance (where you'll see ISO-TP)

- **Bosch DiagnosticTool** and **Brose service tool** speak UDS over ISO 15765-2 CAN transport.
- Sniffing a firmware flash = capturing FF + CF bursts and reassembling them into the transferred firmware (see [[05-Tools/Workflows/Firmware Extraction]]).
- The **diagnostic ID pair** (`0x7E0`/`0x7E8` in automotive) is vendor-proprietary on e-bikes — capture first, identify the request/response IDs, *then* reassemble ISO-TP.
- **CAN FD** changes the math: with 64-byte frames, more UDS payload fits per frame, but ISO-TP framing logic is the same (see [[06-Docs/Standards/CAN FD Specification]]).

---

## Related Notes

- [[06-Docs/Standards/UDS (ISO 14229)]] — the SIDs on top of this transport
- [[06-Docs/Standards/ISO 11898]] — physical + data-link
- [[06-Docs/Standards/CAN 2.0A-B Specification]] — frame format
- [[06-Docs/Standards/CAN FD Specification]] — 64-byte frames (Bosch Smart System)

## Tags

#standard #iso #diagnostic #can #iso-tp #transport #uds #ebike-firmware
