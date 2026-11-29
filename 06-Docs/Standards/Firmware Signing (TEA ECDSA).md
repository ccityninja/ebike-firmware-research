---
title: "Firmware Signing — TEA / ECDSA (Scooter CFW Gate)"
status: reference
tags: [standard, crypto, signing, tea, ecdsa, firmware, cfw]
protocol_name: "Firmware Signing (TEA / ECDSA)"
layer: "application (boot integrity)"
date_created: "2026-11-28"
related:
  - "[[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]]"
  - "[[06-Docs/Standards/BLE (Scooter App Channel)]]"
  - "[[05-Tools/Workflows/Static Analysis]]"
---

# Firmware Signing — TEA / ECDSA (Scooter CFW Gate)

**Scope:** Integrity + authenticity of firmware images on Xiaomi/Ninebot scooters
**Crypto:** TEA (symmetric, obfuscation/encryption), ECDSA (asymmetric, signing)

> **Why this matters.** The newest scooters (Xiaomi ES3, Ninebot x3) don't let you just flash CFW — the DRV **verifies the firmware is signed** before it runs. That's the *whole* difference between "M365: BLE CFW just works" and "x3: needs a segMod MITM." This note explains the two crypto primitives and how each is defeated.

---

## 1. Two different protections, don't confuse them

| Primitive | Purpose | What it blocks | Defeat |
|---|---|---|---|
| **TEA** | *encrypt* the DRV firmware (obfuscate) | reading/modifying the image | recover the TEA key (per-model, community-published) |
| **ECDSA** | *sign* the firmware (authenticate) | flashing an unsigned image | extract/replace the verification public key, or MITM the check |

- **TEA (Tiny Encryption Algorithm)** is a lightweight symmetric cipher — Xiaomi/Ninebot use it to *encrypt* the DRV firmware so it's not trivially readable.
- **ECDSA** is the signature — the bootloader checks the image against a **public key** burned into the DRV. An unsigned (or wrongly-signed) image is rejected.

**The strategic point:** TEA is *confidentiality* (you need the key to read/edit), ECDSA is *integrity* (you need the key to flash). They stack: on the x3 you must **decrypt** (TEA) to understand, **re-sign** (ECDSA) to flash — *or* MITM the whole check.

---

## 2. TEA — the encryption layer

TEA is a 64-bit-block Feistel cipher with a 128-bit key. Xiaomi/Ninebot use it (often a modified variant) to encrypt the DRV firmware image.

**How it's defeated:**

1. **Extract the firmware** ([[05-Tools/Workflows/Firmware Extraction]]) — it's encrypted, so the image is high-entropy (binwalk `-E` shows ~1.0).
2. **Recover the TEA key.** The key lives in the bootloader/flash; per-model TEA keys have been published by the ScooterHacking community (the same way Panasonic's HMAC key was recovered from flash — [[06-Docs/Standards/BMS Handshake Elimination]] §7).
3. **Decrypt** with a TEA implementation (`pytea`, or a ~30-line Python Feistel routine), patch, **re-encrypt**.

**The pattern is identical to every other "keyed crypto on an embedded device":** the cipher is unbroken, the *key storage* is the weak link. TEA is not the hard part — finding the key is.

---

## 3. ECDSA — the signature layer

The bootloader verifies `ECDSA_verify(image, signature, public_key)` before booting. The **public key is in the DRV's flash**.

**Three attack paths, ranked:**

1. **Replace the public key.** If you can reflash the bootloader/verification region (SWD/SWIM), swap the stock pubkey for **your own**, sign your CFW with your own *private* key, and it verifies. This is the cleanest when the flash is writable (older models).
2. **Recover the private key.** ECDSA is secure against this (you can't derive the private key from the public key + signatures) — *unless* the implementation is flawed (reused nonce, small nonce, bad RNG). Some early scooter signers had exactly this flaw; check the community write-ups.
3. **Bypass the check (MITM / glitch).** The **segMod** approach — don't break the crypto at all, intercept the *version/auth handshake* on BLE so the "is this firmware allowed?" decision is fooled at the link layer. Or glitch the "signature valid?" branch (same fault-injection idea as [[02-Analysis/Notes/Brose]] §7).

---

## 4. The version sign-check (>1.7.3)

The Ninebot x3 (and newer) adds a **version gate** on top of signing: firmware ≤1.7.3 is accepted, but **downgrading** to an older (unsigned-friendly) version is rejected. This is the classic anti-downgrade rollback protection.

**The implication:** even if you *have* a valid old firmware, the DRV won't accept it because the version number is too low. The **segMod MITM** works here because it intercepts the version report — the DRV thinks it's running the current version while you flash the old one.

---

## 5. Where this fits the broader picture

| System | Crypto | Attack |
|---|---|---|
| Xiaomi ES3 / Ninebot x3 | TEA + ECDSA | key recovery / pubkey swap / MITM |
| Bosch / Brose | encrypted + signed firmware | glitch RDP + key extract ([[02-Analysis/Notes/Bosch]]) |
| Panasonic battery | HMAC-SHA1 | key-from-flash ([[06-Docs/Standards/BMS Handshake Elimination]] §7) |
| Bafang / TSDZ2 / M365 | *none* | just flash |

**The through-line:** every "hardened" e-bike/scooter uses the same two tricks — *encrypt* the firmware (TEA/AES) and *sign* it (ECDSA/HMAC). And every defeat is the same: the cipher is fine, but the **key is stored on the device you hold**, or the **check is in a place you can reach** (link layer, branch, bootloader). The scooter side (TEA/ECDSA) is the consumer-scale version of the Bosch/Brose problem.

---

## Related

- [[02-Analysis/Notes/Xiaomi_Ninebot_Scooters]] — the brand map + unlock tree
- [[06-Docs/Standards/BLE (Scooter App Channel)]] — the channel these gates sit on
- [[06-Docs/Standards/BMS Handshake Elimination]] — the same keyed-crypto pattern, battery side
- [[05-Tools/Workflows/Static Analysis]] — finding the crypto in flash

## Tags

#standard #crypto #signing #tea #ecdsa #firmware #cfw #ebike-firmware
