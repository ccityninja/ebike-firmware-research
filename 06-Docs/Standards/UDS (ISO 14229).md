---
tags: [standard, protocol, uds, diagnostic, iso]
protocol_name: "UDS (ISO 14229)"
layer: "application"
date_created: "{{date}}"
---

# UDS — Unified Diagnostic Services (ISO 14229)

**Protocol:** UDS | **Layer:** Application (transport over CAN: ISO 15765-2)
**Standard:** ISO 14229-1

## Overview

UDS is the diagnostic protocol automotive (and now e-bike) ECUs expose to a dealer/
diagnostic tool. Bosch and Brose drive units implement UDS over CAN — their dealer
software (Bosch DiagnosticTool, Brose service tool) talks UDS to read/clear DTCs,
read parameters, and flash firmware.

## Common services (SID)

| SID | Service | Use |
|-----|---------|-----|
| 0x10 | DiagnosticSessionControl | enter default/extended/programming session |
| 0x27 | SecurityAccess | unlock (seed/key) for protected functions |
| 0x22 | ReadDataByIdentifier | read a DID (parameter) |
| 0x2E | WriteDataByIdentifier | write a DID |
| 0x2F | InputOutputControlByIdentifier | drive an actuator |
| 0x19 | ReadDTCInformation | read fault codes |
| 0x14 | ClearDiagnosticInformation | clear faults |
| 0x34/0x36/0x37 | RequestDownload/TransferData/ExitTransfer | firmware flash |
| 0x3E | TesterPresent | keep session alive |

## SecurityAccess (0x27) seed/key

UDS locks flashing behind `0x27 SecurityAccess`: the ECU sends a **seed**, the tester
replies with a **key** computed by a secret algorithm + key. This is the *actual*
gatekeeper for firmware flashing on Bosch/Brose. Bypassing requires:

- extracting the key algorithm from the ECU firmware (dump + reverse), or
- a leaked dealer key/seed table, or
- fault injection to skip the check.

## Session flow (flashing)

```
Tester                          ECU
  |-- 0x10 03 (extended) ------>|
  |-- 0x27 01 (seed req) ------>|
  |<-- 0x67 01 <seed> ----------|
  |-- 0x27 02 <key> ----------->|  (key = f(seed, secret))
  |<-- 0x67 02 (ok) ------------|
  |-- 0x34 (request download) ->|
  |-- 0x36 (transfer data) ---->|  (blocks of new firmware)
  |-- 0x37 (exit transfer) ---->|
  |-- 0x11 (ECU reset) -------->|
```

## e-bike relevance

- **Bosch DiagnosticTool** → UDS over CAN to the drive unit.
- **Brose service tool** → UDS over CAN.
- Third-party flashing of these units = finding/exploiting the 0x27 key.

## Related Notes

- [[Standards/ISO 11898]]
- [[Standards/ISO 15765 (Diagnostics on CAN)]]
- [[Analysis/Notes/Bosch]]
- [[Analysis/Notes/Brose]]

## Tags

#standard #uds #diagnostic #iso #can #ebike-firmware