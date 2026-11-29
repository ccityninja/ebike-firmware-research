---
title: "OTA Updates & Anti-Rollback"
status: reference
tags: [attack, ota, anti-rollback, downgrade, firmware-update, mitm]
date_created: "2026-11-28"
related:
  - "[[06-Docs/Standards/Firmware Signing (TEA ECDSA)]]"
  - "[[06-Docs/Standards/UDS (ISO 14229)]]"
  - "[[06-Docs/Standards/BLE (Scooter App Channel)]]"
---

# OTA Updates & Anti-Rollback

**Scope:** The firmware-update channel as an attack surface — how to *keep* a patched firmware accepted, and how to defeat the version checks that reject downgrades.

> **Why this matters.** You flash a derestricted firmware and it works — until the vendor pushes an OTA that re-locks it, or until the bootloader's **anti-rollback** refuses to boot your (older, unsigned-friendly) image. The OTA channel and the rollback counter are the *second half* of the unlock, after the crypto. If you win the crypto but lose the update war, you're re-flashing weekly.

---

## 1. The OTA surface, mapped to e-bikes

| Brand | OTA channel | What rides it |
|---|---|---|
| **Bosch/Brose/Shimano** | dealer tool / app (CAN/UART via dongle) | signed firmware + version bump |
| **Xiaomi/Ninebot** | BLE (app) | CFW, settings, **version sign-check** |
| **Bafang/TSDZ2** | none real (manual flash) | n/a — this is *why* they're open |
| **Rental (Bird/Lime/Spin/Tier)** | cellular IoT brain | fleet OTA + lock, **re-locks the DRV** |

The OTA is a **write over the comms bus** (UDS `0x34` request-download on e-bikes, the GATT OTA characteristic on scooters — [[06-Docs/Standards/UDS (ISO 14229)]], [[06-Docs/Standards/BLE (Scooter App Channel)]]). If you can speak that write channel, you can *inject your own firmware* — which is both the attack and the defence.

---

## 2. Anti-rollback — the version gate

The bootloader keeps a **rollback counter / minimum version** in a non-volatile region (a fuse, a flash page, an OTP word). On boot it checks:

```
is firmware.version >= min_version ?  boot  :  refuse
```

So even a *correctly signed* old firmware is rejected — its version number is below the stored minimum. This is exactly the Ninebot x3 `>1.7.3` gate ([[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] §4) and the same class of thing Bosch/Brose use.

**The three ways around it:**

1. **Patch the version in your firmware** — bump the reported version to *above* the minimum while keeping the old (unlockable) code. Works when the version field isn't itself signed (common — only the *image* is signed, not the version header).
2. **Freeze/reset the rollback counter** — reflash the fuse/flash page that stores `min_version` back to a low value. Needs the bootloader region writable (SWD/glitch).
3. **MITM the version report** — the segMod approach: intercept the *app↔device* version handshake so the device *thinks* it's current while you run old firmware. ([[06-Docs/Standards/BLE (Scooter App Channel)]] §4.)

---

## 3. The OTA downgrade race

A **downgrade attack** is simply: send the vendor's *own* old (less-locked) firmware through the OTA channel, exploiting the fact that the update mechanism may accept it:

- **The check is client-side** — the *app* refuses to offer a downgrade, but the *device's* update handler might accept any signed image (no version compare on the device). Inject the old signed image directly → downgrade succeeds.
- **The version compare is flawed** — some handlers compare only `major.minor`, or compare signed-vs-unsigned fields, letting you slip a "same version, old code" image through.

**The practical test:** capture a legitimate OTA write, replay it with the *old* image substituted, and see if the device accepts it. If it does, you have a clean downgrade — no glitch, no crypto.

---

## 4. Keeping the patch (defending against re-lock)

Once you've flashed your firmware, the vendor's OTA will try to **overwrite it**. Options:

1. **Block the OTA path** — for e-bikes, that's disconnecting/denying the dealer/update service (the dongle isn't present, so no OTA). For scooters, don't connect the app that pushes updates.
2. **Neutralize the update handler** — patch the bootloader/update routine to reject *all* incoming images (or accept only yours). This is the "brick the update, keep the firmware" play.
3. **Rental brain-swap** — for fleet scooters, replacing the cellular IoT brain removes the OTA *control plane* entirely ([[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] §5). No brain = no re-lock.

**The strategic point:** a firmware unlock is not *stable* until you've also neutralized the update channel. The crypto is step one; surviving the next OTA is step two.

---

## 5. Related

- [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]] — the signing the OTA verifies
- [[06-Docs/Standards/UDS (ISO 14229)]] — the e-bike OTA write primitive
- [[06-Docs/Standards/BLE (Scooter App Channel)]] — the scooter OTA + version handshake
- [[05-Tools/Workflows/Dynamic Analysis]] — capturing the live OTA write to replay

## Tags

#attack #ota #anti-rollback #downgrade #firmware-update #mitm #ebike-firmware
