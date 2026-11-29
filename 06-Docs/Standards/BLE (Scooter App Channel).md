---
title: "BLE — Bluetooth Low Energy (Scooter App Channel)"
status: reference
tags: [standard, protocol, ble, scooter, xiaomi, ninebot]
protocol_name: "BLE (Scooter App Channel)"
layer: "application (GATT) + link layer"
date_created: "2026-11-28"
related:
  - "[[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]]"
  - "[[06-Docs/Standards/Firmware Signing (TEA ECDSA)]]"
  - "[[05-Tools/Gadgets/usb-can-adapter]]"
---

# BLE — Bluetooth Low Energy (Scooter App Channel)

**Protocol:** Bluetooth LE | **Layer:** Link + GATT application
**The consumer-scooter entry point (Xiaomi / Ninebot / EUC)**

> **Why this matters.** Consumer scooters (Xiaomi/Ninebot) and EUCs expose **BLE** to the phone app, not CAN/UART like mid-drive e-bikes. The CFW-flash, the settings, and — on the newest models — the **auth handshake** all run over BLE. If you're attacking a scooter, BLE is your bus; understand it the way you understand CAN on a Bosch.

---

## 1. The BLE stack, in one diagram

```
Phone app (vendor GATT client)
   ⇅  BLE (2.4 GHz, GATT)
BLE bridge (nRF52832/nRF52840 on the scooter)
   ⇅  UART (115200 8N1) — the same bus as e-bikes
DRV / ESC (STM32F103/STM8L)  ⇄  BMS
```

The **BLE bridge** is a Nordic nRF52 chip that's the *gateway*: it talks GATT to the phone and UART to the motor controller. Sniff the UART side and you see plaintext comms; sniff the BLE side and you see the app protocol (possibly encrypted on newer models).

---

## 2. GATT — the application layer

- **GATT** = Generic Attribute Profile. Services (UUIDs) contain characteristics (read/write/notify).
- The vendor defines a **proprietary service** with characteristics for: speed setting, region, firmware-version, battery state, OTA (firmware transfer), and auth.
- **Sniffing = finding the characteristic handles** and watching the writes during a legitimate app session (change a setting in the app → see which characteristic changes).

---

## 3. Sniffing BLE (the setup)

```bash
# nRF52840 USB dongle + Wireshark with the Nordic nRF Sniffer
# (sniffer firmware from Nordic's nrf-sniffer-for-ble repo)
# In Wireshark: capture on the dongle, filter ble_*
#   btle.length != 0        → all BLE data
#   btgatt.nordic.uuid      → GATT characteristics

# Alternative: sniff the UART side (plaintext, no BLE crypto)
#   logic analyzer / USB-UART on the bridge→DRV lines at 115200
```

**Strategic point:** the **UART side of the bridge is usually plaintext** while the BLE side may be encrypted. Sniff the UART first — it's the same bus the e-bike side uses, and it's where the DRV commands are plaintext. BLE MITM is only needed when the *app↔bridge* link itself carries the auth (Ninebot x3).

---

## 4. BLE MITM (when the app link is the gate)

**segMod** (Ninebot x3) is the reference BLE MITM:

1. An **ESP32** sits between the phone and the scooter, acting as a BLE relay.
2. It presents as the scooter to the phone, and as the phone to the scooter.
3. It intercepts the **auth/version handshake** — the part that blocks unsigned/downgraded CFW — and lets the user flash a patched firmware.
4. The result: the version sign-check (>1.7.3) is defeated at the *link* layer, without breaking the DRV's crypto.

The same relay technique applies to any BLE device whose *app* enforces the gate — the MITM is the attack when the device's own crypto is intact but the *channel* is trusted.

---

## 5. OTA / CFW over BLE

Xiaomi/Ninebot flash firmware **over BLE** (the OTA characteristic). That's why:

- **BLE CFW** works on unsigned models (M365) — just write the firmware to the OTA characteristic.
- **BLE ≥1.5.5 blocks CFW** — the newer *BLE firmware* itself refuses the write, which is why the downgrade path (ST-Link the old BLE firmware, then BLE-flash) exists.

The OTA write is the same "flash over comms" primitive as UDS `0x34` on e-bikes ([[06-Docs/Standards/UDS (ISO 14229)]]), just on GATT instead of CAN.

---

## 6. Tools

| Tool | Role |
|---|---|
| **nRF52840 dongle** | BLE sniffer (with Nordic sniffer firmware) |
| **Wireshark** | BLE packet decode (Nordic plugin) |
| **ESP32** | BLE MITM (segMod) |
| **ScooterHacking Utility / max.cfw.sh** | CFW generate + flash |
| [[05-Tools/Gadgets/logic-analyzer]] | the UART side (plaintext) |

---

## Related

- [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] — the brand map + unlock decision tree
- [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]] — the crypto behind the CFW gate
- [[05-Tools/Gadgets/usb-can-adapter]] — the CAN equivalent for e-bikes

## Tags

#standard #ble #scooter #xiaomi #ninebot #gatt #ebike-firmware
