---
title: "SMBus 2.0 / 3.0 — the transport under SBS"
status: reference
tags: [standard, protocol, smbus, i2c, bms, transport]
protocol_name: "SMBus 2.0/3.0"
layer: "data-link + application"
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/Smart Battery System (SBS)]]"
  - "[[06-Docs/Standards/BMS Handshake Elimination]]"
  - "[[05-Tools/Scripts/bms-smbus-decoder]]"
---

# SMBus 2.0 / 3.0 — the transport under SBS

**Protocol:** System Management Bus | **Layer:** Data-Link + Application
**Standards:** SMBus 1.1 (1998), 2.0 (2000), 3.0 (2014) | **Spec:** smbus.org

> **Why this matters.** SMBus is the transport the Smart Battery System rides on, which means it's the transport **most e-bike BMS ↔ charger handshakes run on.** It's "I²C with rules": fixed timeouts, defined reset, and a CRC (PEC). If you're spoofing or sniffing a smart battery, you need the *electrical and framing* detail here, not just the register map in the SBS note.

---

## 1. SMBus vs I²C — what actually changes

| Feature | I²C | SMBus | Why it matters for you |
|---|---|---|---|
| Logic levels | 3.3/5 V | 3.3 V (low-power: 1.8 V) | probe at 3.3 V — don't assume 5 V |
| Speed | 100 k–3.4 Mbit/s | **10 k–100 kHz** (3.0 adds 1 MHz) | sniff at 100 kHz default |
| Timeout | none | **25–35 ms** defined | a hung bus self-resets — don't confuse with a fault |
| Clock low timeout | none | 35 ms | |
| PEC (CRC-8) | optional | **defined, often required** | your spoof MUST send correct PEC (§4) |
| Bus reset | none | defined (clock low > 35 ms) | |
| Min clock low/high | none | 4.7 µs | |
| Bus pull-ups | open-drain | open-drain, defined max | |

**The practical takeaway:** SMBus is *slower and stricter* than I²C. A generic I²C logic analyzer capture at the wrong rate or a spoof missing PEC will silently fail against a strict SMBus charger.

---

## 2. Device addressing (the fixed table)

| Address (7-bit) | Device | Direction |
|---|---|---|
| `0x0B` | **Smart Battery** (SBS) | battery is the *slave*, host polls it |
| `0x09` | **Smart Battery Charger** | optional separate node |
| `0x12` | Smart Battery Selector | multi-battery systems |
| `0x08` | **Host** | the master (charger / drive unit) |
| `0x0A` | Smart Battery Manager | |

**On an e-bike** you'll almost always see two nodes: the host (`0x08`) polling the battery (`0x0B`). A "smart charger" appears at `0x09` if the system splits charge control away from the host.

---

## 3. The transaction protocols

SMBus defines specific command protocols beyond raw I²C byte streams. The ones used in battery comms:

| Protocol | Pattern | Use |
|---|---|---|
| **Write Word** | `S addrW CMD lo hi P` | host sets a battery register |
| **Read Word** | `S addrW CMD Sr addrR lo hi P` | **host reads a battery register** (the poll) |
| **Write Byte** | `S addrW CMD data P` | single-byte command |
| **Read Byte** | `S addrW CMD Sr addrR data P` | |
| **Block Read/Write** | variable-length | string reads (ManufacturerName, DeviceName) |
| **Quick Command** | address only, no data | on/off toggle |

The **Read Word** is the workhorse — it's how the charger polls `0x09` (voltage), `0x08` (temp), `0x14` (status). Key detail: `Sr` is a **repeated START** between the command write and the data read. Many I²C libraries handle this; if you bit-bang it yourself you *must* send the repeated START or the battery NACKs.

**Wire decode of a Read Word (voltage poll):**

```
S  0x16  0x09  Sr  0x17  0x2C  0x8F  [PEC]  P
│   │      │    │    │     └─────┴── voltage = 0x8F2C = 36652 mV (36.65 V, little-endian)
│   │      │    │    └─ data byte 1 (hi)
│   │      │    └─ data byte 0 (lo)
│   │      └─ repeated START, read address 0x0B<<1 | 1 = 0x17
│   └─ command = 0x09 (Voltage)
└─ START, write address 0x0B<<1 = 0x16
```

(`0x16` = `0x0B<<1` write; `0x17` = `0x0B<<1 | 1` read.)

---

## 4. PEC — the CRC-8 you must get right

SMBus appends a **CRC-8** (poly `0x07`, init `0x00`, no reflection) over *everything except the START/STOP/PEC byte itself* — i.e. address, command, and data. A strict charger **rejects a spoof with a bad PEC**. Compute it:

```python
def smbus_pec(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc

# Example: Read Word for Voltage (0x09) — PEC over addr+cmd+addr+data
# (actual PEC spans the exact bytes on the wire; verify against capture)
```

**Poly `0x07`** (x⁸+x²+x+1) is the standard CRC-8/SMBus. Note: some vendors use CRC-16 or a custom CRC for their *auth* layer on top — don't confuse the transport PEC (CRC-8) with a vendor auth MAC.

---

## 5. SMBus 3.0 additions (when you see them)

SMBus 3.0 (2014) adds higher speed (1 MHz), and — relevant to e-bikes — **address resolution protocol (ARP)** for dynamic address assignment. Multi-battery systems (like the FIT dual-battery, see [[02-Analysis/Notes/Panasonic]]) may ARP to assign addresses at boot. If you see ARP traffic, the batteries aren't at fixed `0x0B` — they negotiate.

---

## 6. Sniffing & spoofing SMBus in practice

- **Sniff:** a logic analyzer with an I²C/SMBus decoder ([[05-Tools/Gadgets/logic-analyzer]], sigrok/PulseView) or a Bus Pirate in I²C sniffer mode ([[05-Tools/Gadgets/bus-pirate]]). Decode Read Word / Write Word, map commands to the SBS register table.
- **Spoof:** an Arduino/STM32 acting as the `0x0B` slave, answering Read Words with correct values **and correct PEC**. The `bms-smbus-decoder` script (`[[05-Tools/Scripts/bms-smbus-decoder]]`) has a working sketch.
- **Watch the repeated START** — if your capture shows a NACK right after the command byte, the repeated START is missing or the PEC is wrong.

---

## Related Notes

- [[06-Docs/Standards/Smart Battery System (SBS)]] — the register map on top
- [[06-Docs/Standards/BMS Handshake Elimination]] — the bypass/spoof/replace playbook
- [[05-Tools/Scripts/bms-smbus-decoder]] — sniff + spoof sketch
- [[05-Tools/Gadgets/bus-pirate]] — I²C/SMBus probe
- [[05-Tools/Gadgets/logic-analyzer]] — capture/decode

## Tags

#standard #smbus #i2c #bms #transport #pec #ebike-firmware
