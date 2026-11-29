---
title: Xiaomi / Ninebot / Segway & Consumer Scooters — BLE CFW, TEA/ECDSA Signing & Rental Brain-Swap
status: active-research
vendor: Xiaomi (Mijia), Ninebot, Segway (one company), plus Razor/Gotrax/Hover-1 & EUCs
mcu: STM32F103 / STM8L (DRV), STM32 (ESC/BLE), nRF52832 (BLE bridge)
bus: UART (display↔DRV↔BMS, 115200 8N1), BLE (app↔scooter), SWD/SWIM (flash)
tags: [ebike, scooter, xiaomi, ninebot, segway, ble, firmware, tea, ecdsa, cfw]
evidence: unverified
---

# 1. Overview & Ecosystem

**Xiaomi = Ninebot = Segway.** One company; most rental fleets (**Bird/Lime/Spin/Tier**) are re-badged Xiaomi/Ninebot/Okai hardware. The "consumer scooter" world is a distinct domain from mid-drive e-bikes: same STM32 family, but the unlock path runs through **BLE custom firmware (CFW)**, **firmware-signing bypass**, and (for rentals) a **cellular-IoT brain swap** rather than CAN/UART-only hacking.

| Line | Models | MCU | Unlock path | Protection |
|---|---|---|---|---|
| **Xiaomi/Mijia** | M365, Pro, 1S, 3, ES3 | STM32F103 / STM8L | BLE CFW (SHFW) or ST-Link downgrade | M365: none · ES3: **ECDSA + TEA** |
| **Ninebot/Segway** | ES, Max G30, F/G/E, x3 | STM32 | CFW at max.cfw.sh → SHU; x3 needs segMod | **TEA-encrypted DRV**, sign-check >1.7.3 |
| **Rental** (Bird/Lime/Spin/Tier) | re-badged Xiaomi/Ninebot | STM32 + cellular IoT board | **brain swap** the IoT board | hardware + OTA lock |
| **Razor / Gotrax / Hover-1** | cheap scooters | no real firmware | cut limiter wire / P-settings / component swap | n/a |
| **EUCs** (InMotion, King Song, Begode, Veteran) | self-balancing | varies | BLE apps (DarknessBot / EUC World) or custom FW | varies |

**The architectural point** (from the pasted toolkit summary): every e-bike *and* scooter is the same 3-node design rebranded —

```
Phone/App ⇄ [BLE] ⇄ Display (UART 115200) ⇄ [DRV/ESC motor controller] ⇄ (UART) ⇄ [BMS battery]
```

The **display/HMI** is an STM32 (F103/F030); the **DRV/ESC** holds the speed governor; the **BMS** is STM8L + TI **BQ769x0/BQ4050** or Renesas. Understand this once and every brand is the same job.

---

# 2. The BLE channel (the scooter's distinguishing attack surface)

Unlike mid-drives (CAN/UART), consumer scooters expose **Bluetooth** to the phone app. That's both the *entry point* and the *gatekeeper*:

- **BLE bridge** — usually an **nRF52832/nRF52840** (Nordic), speaks the vendor's custom GATT service to the phone and UART to the DRV.
- **Sniffing** — nRF52840 dongle + Wireshark (with the Nordic BLE dissector), or a BLE MITM relay.
- **MITM** — **segMod** (ESP32) sits between phone and Ninebot x3 to intercept the auth handshake (see §7).
- **The firmware lives behind BLE** — Xiaomi/Ninebot push CFW *over BLE*, which is why the "unlock" is a BLE operation, not a UART/CAN one.

The BLE protocol detail is in [[06-Docs/Standards/BLE (Scooter App Channel)]].

---

# 3. Xiaomi / Mijia — the M365 family

| Model | DRV MCU | Firmware | Unlock |
|---|---|---|---|
| **M365** (1st gen) | STM32F103 | stock, no signing | BLE CFW, or ST-Link flash |
| **M365 Pro** | STM32F103 | stock | BLE CFW |
| **1S** | STM32F103 | stock | BLE CFW |
| **3 / ES3** | STM32F103 | **signed** | CFW needs signing bypass |

**The M365 unlock (no crypto, the classic):**

1. **BLE CFW path** — flash **SHFW (ScooterHacking Firmware)** or similar over BLE via **ScooterHacking Utility** (`scooterhacking.org`). This raises the speed cap, unlocks cruise, etc.
2. **ST-Link downgrade path** — if the stock BLE firmware is ≥1.5.5 (which blocks BLE CFW), flash the *old* BLE firmware via **ST-Link SWD** first, *then* BLE-flash the CFW. This is the "downgrade to re-enable CFW" dance.

**ES3 (and newer):** adds **ECDSA signing** on the DRV firmware + **TEA** encryption. CFW must be *signed* to flash — the signing key has been extracted per-model by the community (see [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]]). The M365 "just works"; the ES3 is a real crypto target.

---

# 4. Ninebot / Segway — ES, Max G30, F/G/E, x3

| Model | DRV | Protection | Unlock |
|---|---|---|---|
| **ES1/ES2/ES4** | STM32 | none early | BLE CFW |
| **Max G30** | STM32 | none | **max.cfw.sh** generator → CFW |
| **F/G/E series** | STM32 | sign-check | CFW (community) |
| **x3** (new) | STM32 | **TEA-encrypted DRV + sign-check >1.7.3** | **segMod ESP32 MITM** |

**The Max G30 flow (the canonical Ninebot unlock):**

1. Go to **max.cfw.sh** (web CFW generator) — pick model, region, and the options you want (speed, region unlock, cruise, BMS tweaks).
2. It produces a firmware bundle; flash via **ScooterHacking Utility (SHU)**.
3. The generator does the signing for you — no manual crypto.

**The x3 (the hard one):** the DRV firmware is **TEA-encrypted** and there's a **firmware-version sign-check >1.7.3** that rejects downgrades. The community answer is **segMod** — an **ESP32 BLE MITM** that sits between the app and the scooter, intercepts the auth/version handshake, and lets you flash unsigned CFW. This is the same class of problem as the Bosch/Brose dealer auth ([[02-Analysis/Notes/Bosch]]), just on the BLE layer.

---

# 5. Rental fleets — the brain-swap

Bird/Lime/Spin/Tier scooters are **re-badged Xiaomi/Ninebot/Okai** with an added **cellular IoT board** (the "brain") that does GPS, OTA, and ride auth. The DRV underneath is the same STM32.

**The unlock is a hardware brain-swap**, not firmware:

1. Open the stem/neck — the IoT brain is a separate module (usually a 4G/LTE board + GPS, a SIM slot).
2. **Remove or replace the brain** with a blank/neutral one (or a DIY ESP32/STM32 that emulates the expected UART to the DRV).
3. The DRV then boots without the fleet lock (no OTA re-lock, no auth timeout).

**Why swap, not flash:** the fleet lock is enforced by the *brain's* OTA + auth, and the DRV may be signed. Replacing the brain removes the fleet's control plane entirely. This is the rental-economy version of "replace the BMS" ([[06-Docs/Standards/BMS Handshake Elimination]] §9).

---

# 6. Razor / Gotrax / Hover-1 — no real firmware

These cheap units have **no reflashable firmware worth targeting** — the limiter is a hardware or config-level thing:

- **Cut the limiter wire** (Razor's classic speed governor is often a physical jumper/wire on the controller).
- **P-settings** (Gotrax/Hover-1 expose a menu of P-parameters — P0–P9 — that includes a max-speed setting).
- **Component swap** (higher-winding motor, bigger battery, or a generic controller).

No crypto, no firmware RE — the "attack" is finding the limiter and removing it. This is the same category as the voltage-only e-bike controllers ([[02-Analysis/Notes/KT_Generic]], [[02-Analysis/Notes/Phaserunner]]).

---

# 7. EUCs (Electric Unicycles)

InMotion, King Song, Begode, Veteran — self-balancing, firmware does the *balancing* (it's not just a speed governor):

- **BLE apps** — **DarknessBot** and **EUC World** are the community apps that talk to the wheel over BLE, expose parameters, and (on some models) flash CFW.
- **Custom firmware** — Begode and InMotion have active CFW scenes; the balance loop and speed limit are patchable.
- **Protection varies** — from open (older Begode) to signed (newer InMotion).

EUC firmware is the *deepest* reverse-engineering of the consumer set because the balancing is a real-time control loop — but the entry is the same BLE channel as scooters.

---

# 8. The unlock decision tree (consumer side)

```
What is it?
├─ Cheap Razor/Gotrax/Hover-1 → no firmware → cut wire / P-settings / swap
├─ Xiaomi M365/Pro/1S → no signing → BLE CFW (SHFW), or ST-Link downgrade if BLE ≥1.5.5
├─ Ninebot Max G30 → max.cfw.sh generator → CFW via SHU
├─ Xiaomi ES3 / Ninebot F/G/E → signed → CFW + signing bypass (TEA/ECDSA)
├─ Ninebot x3 → TEA DRV + version sign-check → segMod ESP32 BLE MITM
└─ Rental (Bird/Lime/Spin/Tier) → brain-swap the IoT board
```

The pattern: **older = open, newer = signed**. The crypto (TEA/ECDSA) appears only on the newest models (ES3, x3) — exactly like the e-bike side where Bosch/Brose are keyed and Bafang/TSDZ2 are open.

---

# 9. Tools & links

| Tool | Purpose | Link |
|---|---|---|
| **ScooterHacking Utility** | flash Xiaomi/Ninebot CFW | scooterhacking.org |
| **max.cfw.sh** | Ninebot CFW generator (web) | max.cfw.sh |
| **SHFW** | Xiaomi community firmware | github.com (ScooterHacking) |
| **segMod** | Ninebot x3 ESP32 BLE MITM | github.com (community) |
| **nRF52840 dongle** | BLE sniffing | nordicsemi.com |
| **ST-Link V2/V3** | SWD flash + downgrade | st.com |
| **DarknessBot / EUC World** | EUC BLE apps | app stores |

---

# 10. Related

- [[06-Docs/Standards/BLE (Scooter App Channel)]] — the BLE protocol layer
- [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]] — the signing-bypass crypto
- [[06-Docs/Standards/BMS Handshake Elimination]] — the battery gate (same class of problem)
- [[02-Analysis/Notes/Bosch]] — the dealer-auth analogue on the e-bike side
- [[05-Tools/Gadgets/ST-Link]] — the SWD/SWIM flashing workhorse

## Tags

#scooter #xiaomi #ninebot #segway #ble #firmware #tea #ecdsa #cfw #ebike-firmware
