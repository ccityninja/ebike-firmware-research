---
title: "Fault Injection & Voltage Glitching"
status: reference
tags: [attack, fault-injection, glitching, voltage-glitch, emfi, rdp]
date_created: "2026-11-28"
related:
  - "[[05-Tools/Workflows/Firmware Extraction]]"
  - "[[02-Analysis/Notes/Bosch]]"
  - "[[02-Analysis/Notes/Brose]]"
  - "[[06-Docs/Standards/Firmware Signing (TEA ECDSA)]]"
---

# Fault Injection & Voltage Glitching

**Scope:** Bypassing readout protection (RDP), boot security, and signature checks on e-bike MCUs by *disturbing* them at the exact wrong moment.

> **Why this matters.** Bosch/Brose/Shimano set RDP (readout protection) so `st-flash read` returns garbage. The firmware is *right there in flash* — the protection is just a fuse + a compare in the boot ROM. Fault injection skips that compare, or drops the fuse check, and the flash reads clean. This is the difference between "locked out" and "dumped."

---

## 1. What fault injection actually is

The MCU executes a **security check** at boot: *"is RDP set? if so, refuse debug/flash-read access."* That check is a handful of instructions — a compare + a conditional branch. Fault injection **glitches the clock or power at the moment of that compare**, so the CPU reads a wrong value, takes the wrong branch, and **believes RDP is off**. Nothing is "cracked" cryptographically; you've *disturbed the physics* of the check.

The three vectors, by how you disturb the chip:

| Vector | Mechanism | Cost | Use case |
|---|---|---|---|
| **Voltage glitching** | drop VDD (or Vcore) for ~ns at the check | $ (cheap) | STM32 RDP, most common first try |
| **Clock glitching** | inject a spurious clock edge / stretch | $ | where the clock is externally accessible |
| **EMFI** (electromagnetic) | a coil pulse induces a local fault | $$$ (PicoEMP, ChipShouter) | chips you can't reach power/clock on, potted BMS |

---

## 2. Voltage glitching — the STM32 RDP case

The target: an STM32F1/F4 with **RDP level 1** set (the common Bosch/Brose/Bafang lockdown).

**The setup (ChipWhisperer-Lite / a glitch-capable board, or a raw MOSFET crowbar):**

```
STM32 VDD ────┬──── to glitch driver (MOSFET switch to ground)
              │
              └──── 3.3V supply (current-limited)

SWDIO/SWCLK ───── to ST-Link/OpenOCD (to READ the flash after the glitch lands)
NRST ───────────── to the glitcher (trigger + reset loop)
```

**The loop:**

1. **Reset the target** and arm the glitch timer.
2. At the moment the boot ROM checks RDP (a fixed number of clock cycles after reset), **drop VDD for ~5–50 ns**.
3. The CPU reads a corrupt RDP flag → proceeds as if unlocked.
4. Immediately `st-flash read dump.bin 0x08000000 0x20000` before the chip re-locks or browns out.

**The hard part is timing** — you sweep the glitch offset/duration across thousands of resets until the compare lands wrong. Tools do this sweep automatically.

---

## 3. Tools

| Tool | Role | Link |
|---|---|---|
| **ChipWhisperer** (Lite/Pro/Husky) | integrated glitch + capture, the standard | newae.com |
| **PicoEMP** | cheap EMFI (Raspberry Pi Pico + HV pulse) | github.com/newaetech/chipshouter-picoemp |
| **ChipShouter** | commercial EMFI | newae.com |
| **Glitch-Die / MOSFET crowbar** | bare-bones voltage glitch, DIY | community designs |
| **HackRF / custom** | clock glitching on exposed clocks | various |

For a first STM32 RDP attempt, **ChipWhisperer-Lite** is the pragmatic choice — it does voltage glitching + the reset/trigger loop out of the box.

---

## 4. What glitching gets you (the e-bike payoff)

| Target | Protection | Glitch result |
|---|---|---|
| **Bosch/Brose/Shimano DRV** | RDP level 1/2 | dump flash → disassemble → patch limiter/signature |
| **Panasonic BMS** (Renesas M37512) | no RDP (6502-core, likely open) | *don't need* to glitch — just dump (see below) |
| **Bafang** (locked units) | RDP level 1 | dump → recover config/limits |
| **Boot signature check** | ECDSA verify in ROM | glitch the "valid?" branch → boot unsigned CFW |

**Honest boundary:** glitching is **probabilistic and destructive-ish** — you may brown out the chip, and you *will* try hundreds of glitch attempts. It's the last resort when SWD is genuinely locked. If the chip has **RDP level 2** (permanent, debug fused off), glitching is the *only* software path and often fails — hardware read (decapping + microprobing) is the fallback.

---

## 5. When you *don't* need to glitch (check first)

Before building a glitch rig, confirm the chip is actually locked:

```bash
st-info --probe            # does it enumerate at all?
st-flash read test.bin 0x08000000 0x100
xxd test.bin | head        # all 0xFF/0x00 = locked or empty; real data = open
```

- **STM32F1/F3/F4** — RDP is common; glitch candidate.
- **STM8S105/208** (TSDZ2/KT) — **no RDP in the same sense**; usually SWIM-dumps fine.
- **Renesas M37512** (Panasonic) — **6502-core, no RDP**; dump directly with a cheap programmer (this is why the Panasonic key is recoverable in principle, [[02-Analysis/Notes/Panasonic]] §7).

**The lesson:** glitching is a tool for the *locked* targets (Bosch/Brose/Shimano). Most of the e-bike ecosystem (Bafang/TSDZ2/KT/VESC) isn't locked at all — don't reach for a glitcher when `st-flash read` already works.

---

## Related

- [[05-Tools/Workflows/Firmware Extraction]] — the dump you're glitching to enable
- [[06-Docs/Standards/Side-Channel Power Analysis]] — the *other* "disturb the physics" attack (passive, no glitch)
- [[02-Analysis/Notes/Bosch]] / [[02-Analysis/Notes/Brose]] / [[02-Analysis/Notes/Shimano]] — the locked targets
- [[06-Docs/Standards/Firmware Signing (TEA ECDSA)]] — glitching the signature check instead

## Tags

#attack #fault-injection #glitching #voltage-glitch #emfi #rdp #ebike-firmware
