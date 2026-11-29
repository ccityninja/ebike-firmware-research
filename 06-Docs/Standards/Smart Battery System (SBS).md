---
title: "Smart Battery System (SBS)"
status: reference
tags: [standard, protocol, smbus, bms, battery, sbs, i2c]
protocol_name: "Smart Battery System (SBS)"
layer: "application"
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/SMBus 2.0-3.0]]"
  - "[[06-Docs/Standards/BMS Handshake Elimination]]"
  - "[[05-Tools/Scripts/bms-smbus-decoder]]"
---

# Smart Battery System (SBS)

**Protocol:** SBS over SMBus (I²C-compatible) | **Layer:** Application
**Standards:** SBS 1.0 (1995), 1.1 (1998), SBS-IF | **Device address:** `0x0B` (smart battery)
**Reference spec:** SBS-IF "Smart Battery Data Specification" (sbs-forum.org)

> **Why this matters.** SBS is the *lingua franca* of smart batteries — it's how a battery tells a host "here's my voltage, current, temperature, state of charge, and identity." A huge fraction of e-bike BMSs implement SBS **underneath** a proprietary auth layer: the register reads are free and open, but a vendor challenge gates the actual charge enable. **Know the register map cold, and you can read any SBS battery's state for free — and spoof it where the auth is absent or weak.**

---

## 1. The model — what SBS actually standardizes

SBS defines three actors and their shared vocabulary:

```
   HOST (charger / drive unit)  ──── SMBus ────  SMART BATTERY (0x0B)
                                     │
                                     └─── SMART CHARGER (0x09) — optional, separate node
```

- The **Smart Battery** reports state over a fixed register map (the "Smart Battery Data").
- The **Smart Charger** (optional) can *read* the battery and adjust its own output, or just let the host mediate.
- The **Host** polls the battery and decides when to energize the DC rail.

The whole thing is **read-mostly**: the battery is a server of registers; the host/charger is the client that polls. That's why it's so spoofable — the battery just has to *answer correctly*.

---

## 2. The full register map (Smart Battery Data)

The core command set uses the SMBus **Read Word** / **Write Word** protocol at address `0x0B`. Each "register" is a command code. The full set you'll actually encounter on an e-bike BMS:

| Cmd (hex) | Name | Format | Notes (the ones that matter for hacking) |
|---|---|---|---|
| 0x00 | ManufacturerAccess | vendor | **Vendor backdoor.** Reads/writes vendor-specific functions (reset, unlock, cell-dump, calibration). This is where proprietary "challenge" often lives. |
| 0x01 | RemainingCapacityAlarm | mAh | |
| 0x02 | RemainingTimeAlarm | min | |
| 0x03 | BatteryMode | flags | **Charge-controller mode bits** — see §4, controls whether battery allows charge |
| 0x04 | AtRate | mA | |
| 0x05 | AtRateTimeToFull | min | |
| 0x06 | AtRateTimeToEmpty | min | |
| 0x07 | AtRateOK | bool | |
| 0x08 | **Temperature** | 0.1 K (offset 2731.5) | `raw/10 - 273.15 = °C`. Charger refuses charge if out of range. **Key spoof target.** |
| 0x09 | **Voltage** | mV | Pack voltage. Charger matches its CV target to this. |
| 0x0A | **Current** | mA, signed (+=charge) | Signed 2's complement. |
| 0x0B | AverageCurrent | mA signed | |
| 0x0C | MaxError | % | |
| 0x0D | **RelativeStateOfCharge** | % | 0–100. |
| 0x0E | AbsoluteStateOfCharge | % | |
| 0x0F | RemainingCapacity | mAh | |
| 0x10 | FullChargeCapacity | mAh | |
| 0x11 | RunTimeToEmpty | min | |
| 0x12 | AverageTimeToEmpty | min | |
| 0x13 | AverageTimeToFull | min | |
| 0x14 | **BatteryStatus** | flags | **The charge-enable gate** — see §3 |
| 0x15 | CycleCount | count | |
| 0x16 | DesignCapacity | mAh | |
| 0x17 | DesignVoltage | mV | |
| 0x18 | SpecificationInfo | — | SBS version nibbles |
| 0x19 | ManufacturerDate | date | |
| 0x1A | SerialNumber | 2 bytes | |
| 0x1B–0x1F | (reserved / manufacturer) | | |
| 0x20 | ManufacturerName | string | |
| 0x21 | DeviceName | string | **Often names the exact BMS + bike model** — gold for identification |
| 0x22 | DeviceChemistry | string | e.g. "LION", "LFP" |
| 0x23 | ManufacturerData | blob | vendor |

> **The three registers that gate charging:** `0x08` Temperature, `0x09` Voltage, `0x14` BatteryStatus. A charger typically reads all three and only energizes the rail when temperature is in range, voltage is sane, and no alarm bits are set. **That's the whole gate** on a non-DRM battery — spoof those three and a dumb charger will charge it.

---

## 3. BatteryStatus (0x14) — the bit-level gate

This is the single most important register. It's a 16-bit flag word:

| Bit | Mask | Name | Meaning |
|---|---|---|---|
| 15 | 0x8000 | OVER_CHARGED_ALARM | pack over voltage limit |
| 14 | 0x4000 | TERMINATE_CHARGE_ALARM | charger should stop now |
| 13 | 0x2000 | OVER_TEMP_ALARM | |
| 12 | 0x1000 | TERMINATE_DISCHARGE_ALARM | |
| 11 | 0x0800 | REMAINING_CAPACITY_ALARM | |
| 10 | 0x0400 | REMAINING_TIME_ALARM | |
| 9 | 0x0200 | INITIALIZED | battery has been initialized |
| 8 | 0x0100 | CHARGING | **charge current flowing** |
| 7 | 0x0080 | FULLY_CHARGED | |
| 6 | 0x0040 | FULLY_DISCHARGED | |
| 5 | 0x0020 | (reserved) | |
| 4 | 0x0010 | (reserved) | |
| 3 | 0x0008 | REMAINING_TIME_ALARM (legacy) | |
| 2 | 0x0004 | REMAINING_CAPACITY_ALARM (legacy) | |
| 1 | 0x0002 | DISCHARGING | |
| 0 | 0x0001 | (reserved) | |

**To force charge enable:** reply with `0x14 = 0x0280` (INITIALIZED + CHARGING, no alarms) or just `0x0000` on a lenient charger. The charger sees "no alarms, charging allowed" and closes the rail.

---

## 4. BatteryMode (0x03) — charge-controller bits

Controls *how* the battery behaves as a charge controller:

| Bit | Mask | Meaning |
|---|---|---|
| 15 | 0x8000 | INTERNAL_CHARGE_CONTROLLER — battery has one |
| 14 | 0x4000 | PRIMARY_BATTERY_SUPPORT |
| 13 | 0x2000 | (reserved) |
| 9 | 0x0200 | CHARGE_CONTROLLER_ENABLED |
| 0 | 0x0001 | BATTERY_CAPACITY_MODE (0=mAh, 1=10mWh) |

A host that sees `INTERNAL_CHARGE_CONTROLLER` set will *defer* charge control to the battery — which is exactly what you want when emulating (you take over the logic). If it's clear, the host/charger drives charging and you just report sane numbers.

---

## 5. Reading a real SBS battery (code)

The `bms-smbus-decoder` note has the full sniff/spoof sketch; here's the minimal read using an Arduino or any I²C master:

```cpp
// Arduino: read the three gate registers from an SBS battery at 0x0B
#include <Wire.h>
#define BAT 0x0B

uint16_t readWord(uint8_t cmd) {
  Wire.beginTransmission(BAT);
  Wire.write(cmd);
  Wire.endTransmission(false);   // repeated START
  Wire.requestFrom(BAT, (uint8_t)2);
  uint16_t lo = Wire.read();     // SMBus words are little-endian
  uint16_t hi = Wire.read();
  return (hi << 8) | lo;
}

void setup() {
  Wire.begin();
  Serial.begin(115200);
  uint16_t v  = readWord(0x09);      // voltage mV
  uint16_t t  = readWord(0x08);      // temp (0.1K)
  uint16_t st = readWord(0x14);      // status flags
  Serial.printf("V=%dmV  T=%.1fC  status=0x%04X\n", v, t/10.0 - 273.15, st);
}
```

**Note the little-endian word order** — SMBus reads words low-byte-first. Getting this backwards is the #1 beginner bug and produces garbage values that look "almost right."

---

## 6. Spoofing (the actual attack)

Two levels:

### 6.1 Passive spoof — answer the polls
An Arduino/STM32 on the SMBus lines *pretends to be* the battery at `0x0B`, answering `0x08/0x09/0x14` (and anything else) with sane values. This defeats a charger that only checks SBS registers.

### 6.2 Active MITM — bridge a real pack to a locked charger
If the charger also *writes* ManufacturerAccess (0x00) challenges, you bridge: your MCU reads the real battery's registers, but *interposes* on the auth by answering the challenge itself (or forwarding and logging). This is the setup for reverse-engineering a vendor's `0x00` auth.

The `ManufacturerAccess` (0x00) register is where vendors hide their real DRM — often a two-word sequence: write a challenge word, read back the response. Capture those exchanges (see [[06-Docs/Standards/BMS Handshake Elimination]] §5) to map the auth.

---

## 7. SBS vs the proprietary e-bike layers

| Layer | Standard? | What it adds |
|---|---|---|
| SBS registers (0x08/09/14 etc.) | **Open** | telemetry — free to read |
| ManufacturerAccess (0x00) | **Vendor** | the DRM/challenge gate |
| Charge FET control | **Vendor** | physical enable, often independent of SBS |

The strategic point: **SBS gives you the telemetry for free; the vendor lock is in 0x00 + the FET.** Attack the FET (bypass) or the 0x00 auth (spoof/extract), never the telemetry (it's already yours).

---

## Related Notes

- [[06-Docs/Standards/SMBus 2.0-3.0]] — the transport + PEC-8
- [[06-Docs/Standards/BMS Handshake Elimination]] — the full bypass/spoof/replace playbook
- [[05-Tools/Scripts/bms-smbus-decoder]] — sniff + spoof sketch

## Tags

#protocol #smbus #sbs #bms #battery #standard #ebike-firmware
