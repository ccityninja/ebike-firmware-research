---
title: "CAN FD Specification (ISO 11898-1:2015)"
status: reference
tags: [standard, protocol, can-fd, communication, bosch]
protocol_name: "CAN FD (ISO 11898-1:2015)"
layer: "data-link"
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/CAN 2.0A-B Specification]]"
  - "[[06-Docs/Standards/ISO 11898]]"
  - "[[05-Tools/Scripts/can-sniffer]]"
  - "[[05-Tools/Gadgets/usb-can-adapter]]"
---

# CAN FD Specification (ISO 11898-1:2015)

**Protocol:** CAN with Flexible Data-Rate | **Layer:** Data-Link
**Standard:** ISO 11898-1:2015
**The Bosch Smart System bus**

> **Why this matters.** CAN FD extends classic CAN with a faster data phase (up to 8 Mbit/s) and up to **64-byte** payloads. Bosch's **Smart System** (2021+, "Rim Magnet") runs CAN FD between drive unit, battery, and display. **A classic CANable adapter cannot decode it** — you need an FD-capable adapter. If you plug a standard CANable into a Bosch Smart System and see nothing but error frames, this is why.

---

## 1. CAN FD vs classic CAN 2.0

| Feature | CAN 2.0 | CAN FD |
|---|---|---|
| Max payload | 8 bytes | **64 bytes** |
| Arbitration rate | up to 1 Mbit/s | up to 1 Mbit/s (unchanged) |
| Data rate | = arbitration | **up to 8 Mbit/s** (switches via BRS) |
| Frame format | fixed | **FDF bit** enables FD |
| CRC | 15-bit | **17/21-bit** (stronger, for the longer frames) |
| DLC | 4-bit, 0–8 | 4-bit, coded 0–64 (0–8, 12, 16, 20, 24, 32, 48, 64) |

**The key idea:** arbitration happens at the *slow* classic rate (so legacy and FD nodes coexist), then the **data phase switches to the faster rate** (BRS bit set). Frames are longer (64 B) and CRC is stronger to compensate.

---

## 2. Frame format (FD)

```
+-----+-----------+-----+-----+------+-----+-----+--------+-------+------+-----+-----+
| SOF | ID+flags  | IDE | FDF | rsvd | BRS | ESI | 4-bit  | 0–64B | CRC  | ACK | EOF |
| (1) |           | (1) | (1) | (1)  | (1) | (1) | DLC    | data  |17/21 | (2) | (7) |
+-----+-----------+-----+-----+------+-----+-----+--------+-------+------+-----+-----+
  FDF = FD frame indicator (1 = FD)      BRS = bit-rate switch (data phase faster)
  ESI = error state indicator            DLC = coded length (supports 64)
```

- **FDF=1** marks an FD frame; a classic-CAN controller can't even *see* it as valid (that's why old adapters choke).
- **BRS=1** switches the data phase to the higher bitrate; **BRS=0** keeps it at arbitration speed (still 64-byte capable).
- **ESI** lets a node flag "I'm error-passive."

---

## 3. Bosch Smart System — the FD use case

Bosch's **Smart System** (Rim Magnet, 2021+) uses CAN FD for drive-unit↔battery↔display. What that means for research:

- **You must use an FD-capable adapter:** **CANable Pro** (candleLight FD), **PCAN-USB FD**, or an **MCP2517FD/MCP2518FD** board. A classic CANable/SN65HVD230 only sees error frames.
- **Linux SocketCAN** supports FD natively:
  ```bash
  sudo ip link set can0 up type can bitrate 500000 dbitrate 2000000 fd on
  candump can0 -t a -e     # -e for extended IDs; FD frames show 64-byte payloads
  ```
- **Transceiver:** the FD data phase at 2 Mbit/s needs a transceiver rated for it (the SN65HVD230 tops out near 1 Mbit/s; use a TCAN1042/ISO1042-class for FD). The adapter's transceiver, not just the controller, must be FD-capable.

---

## 4. Sniffing Bosch Smart System (FD) — the full recipe

```bash
# 1. bring up the FD interface (arbitration 500k, data 2M)
sudo ip link set can0 up type can bitrate 500000 dbitrate 2000000 fd on

# 2. capture — FD frames print with 64-byte payloads
candump can0 -t a -e -l   # log to file

# 3. reassemble ISO-TP over FD if you're watching a flash session
#    (see ISO 15765 — same framing, more data per frame)
```

**Gotchas:**
1. **Wrong data rate** → no frames at all. Bosch Smart System commonly runs **500 k arbitration / 2 M data**; try other pairs (250k/1M) if silence.
2. **Termination still required** — FD or not, the 120 Ω resistors are mandatory on the bench harness.
3. **The 64-byte payloads** are the tell — if your capture shows 8-byte frames only, you're either on a classic-CAN Bosch (pre-2021 Active Line/Performance Line) or the wrong rate.

---

## 5. Classic vs Smart System — don't confuse them

| System | Years | Bus | Adapter |
|---|---|---|---|
| Bosch **Active Line / Performance Line** (pre-2021) | classic | CAN 2.0 (8-byte) | any CANable |
| Bosch **Smart System** (Rim Magnet) | 2021+ | **CAN FD** (64-byte) | CANable Pro / PCAN-USB FD |

The Bosch note ([[02-Analysis/Notes/Bosch]]) documents the Smart System's FD specifics and the auth. Don't assume "Bosch = one bus."

---

## Related Notes

- [[06-Docs/Standards/CAN 2.0A-B Specification]] — classic CAN
- [[06-Docs/Standards/ISO 11898]] — physical + data-link
- [[05-Tools/Scripts/can-sniffer]] — SocketCAN capture
- [[05-Tools/Gadgets/usb-can-adapter]] — adapter selection
- [[02-Analysis/Notes/Bosch]] — Smart System details

## Tags

#protocol #can-fd #data-link #standard #bosch #ebike-firmware
