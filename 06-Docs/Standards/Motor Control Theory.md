---
title: "Motor Control Theory — FOC / PMSM / BLDC"
status: reference
tags: [reference, motor-control, foc, pmsm, bldc]
date_created: "2026-11-28"
related:
  - "[[02-Analysis/Notes/VESC_Based]]"
  - "[[02-Analysis/Notes/ASI_Accel]]"
  - "[[02-Analysis/Notes/VOTOL]]"
---

# Motor Control Theory — FOC / PMSM / BLDC

**Scope:** The control theory inside the drive unit — what the firmware is *actually doing*, and where the speed/torque limiters sit.

> **Why this matters.** To patch a speed limiter or throttle map you don't just find a constant — you need to understand the **control loop** the firmware runs. FOC is the algorithm; the limiter is a **clamp on the Iq (torque) reference**. Know where that clamp is in the loop and you know exactly what byte to change.

---

## 1. BLDC vs PMSM vs FOC — the naming

| Term | Meaning |
|---|---|
| **BLDC** (brushless DC) | the motor type (no brushes, permanent magnets on rotor) |
| **PMSM** (permanent-magnet synchronous motor) | BLDC with sinusoidal back-EMF — what e-bikes use |
| **FOC** (field-oriented control) | the *control algorithm* that drives PMSM efficiently |
| **Trapezoidal (6-step)** | the simpler commutation some cheap controllers use |

**E-bike drives are PMSM + FOC.** (The cheap KT-style controllers are often trapezoidal; VESC/ASI/VOTOL are FOC.) The difference matters: FOC has a *torque loop* you patch; 6-step has a *PWM duty* you patch.

---

## 2. The FOC pipeline (the transforms)

```
abc (3-phase) ──Clarke──▶ αβ (2-phase stationary) ──Park──▶ dq (rotating)
   dq ──inverse Park──▶ αβ ──SVM──▶ 3-phase PWM to the MOSFETs
```

- **Clarke transform:** 3-phase → 2-phase orthogonal (αβ). Removes the redundant third phase.
- **Park transform:** stationary αβ → rotating dq frame, locked to the rotor angle θ. This is the magic — in dq, the AC motor looks like a DC motor.
- **SVM (space-vector modulation):** dq voltage → the actual 6 PWM channel duty cycles.

**Key equations (the ones the firmware runs):**

```
Vα = Va - 0.5·Vb - 0.5·Vc
Vβ = (√3/2)·(Vb - Vc)

Vd =  Vα·cos(θ) + Vβ·sin(θ)
Vq = -Vα·sin(θ) + Vβ·cos(θ)

Te = 1.5 · p · (Ψd·Iq - Ψq·Id)     # torque, p = pole pairs
```

---

## 3. The control loop (where the limiters live)

```
                    ┌────────── speed setpoint (rider/PAS/throttle)
                    ▼
[speed PI] → Iq_ref ──[clamp: MAX CURRENT]──▶ [current PI (dq)] → SVM → motor
                    ▲                          ▲
                    │                          │
             ω (measured)               Id, Iq (measured)
```

**The two limiters and where they sit:**

1. **Speed limit** = a clamp on the **speed setpoint** (or on `ω_ref`). When you patch "25 km/h → 45 km/h," you're raising this clamp. In firmware it's a `CMP` against a constant (the `0x09C4` = 2500 = 25.0 km/h in Bafang).
2. **Torque/current limit** = a clamp on **Iq_ref** (the phase current). This is the "amp limit" — patching it gives more torque, not more speed.

**The distinction is the #1 thing people get wrong:** speed limit ≠ current limit. Speed is the electrical frequency (rpm); current is torque (Nm). Patching one does not raise the other.

---

## 4. Sensing — how the firmware knows position

| Method | How it works | Where |
|---|---|---|
| **Hall sensors** (60°/120°) | 3 digital Halls on the stator, give 6-step position | cheap KT/VOTOL, some mid-drives |
| **Sensorless BEMF** | back-EMF zero-crossing → rotor position | sensorless TSDZ2 modes, VESC |
| **Sensorless HFI** | high-freq injection → saliency → position at standstill | high-end FOC (ASI, VESC) |
| **Encoder/resolver** | absolute position | industrial, rare in e-bikes |

**Why it matters for hacking:** sensorless = fewer parts to fail but the firmware's BEMF observer is *sensitive* — a "speed hack" that raises the electrical frequency beyond what the observer can track causes loss-of-sync (motor stutters/dies). That's why derestricting a sensorless drive has a *real* ceiling, not just a legal one.

---

## 5. Torque sensor + PAS (the rider input)

- **PAS (cadence)** — a cadence sensor (magnet ring) gives pedal speed; the firmware maps cadence → assist current.
- **Torque sensor** — a bottom-bracket strain gauge gives actual rider torque; the firmware multiplies it by the assist ratio.
- **Throttle** — an ADC input, maps directly to Iq_ref (bypasses PAS).

**The throttle map and PAS table are two more patch targets** beyond the speed limit — changing the assist curve is a "tune," not a "derestrict," but it lives in the same firmware region ([[02-Analysis/Notes/KT_Generic]] §8 documents the KT P-settings version of this).

---

## 6. The MCU peripherals that run FOC

| Peripheral | Role |
|---|---|
| **Advanced timer (TIM1/8)** | 6-channel PWM + dead-time insertion + ADC trigger |
| **ADC (injected/regular)** | phase-current sampling on the shunt, synced to PWM |
| **Comparator** | hardware over-current fault (fast, no firmware) |
| **DMA** | ADC → RAM current reconstruction without CPU |
| **FPU (Cortex-M4/M7)** | the Clarke/Park + PI math (or fixed-point on M0/M3) |

**This table is your static-analysis map** — when you find the PWM timer config in Ghidra, the FOC loop is right next to it. The ADC-trigger interrupt is where the current controller runs ([[05-Tools/Workflows/Static Analysis]] §3).

---

## 7. Why a "speed hack" has a ceiling (the honest part)

1. **Electrical frequency limit** — the BEMF observer / Hall decode has a max electrical rpm; exceed it → loss of sync.
2. **Back-EMF vs bus voltage** — at speed, motor back-EMF approaches the battery voltage; the controller can't push more current (field weakening only helps so much).
3. **Thermal** — more current = more heat in the windings/FETs; the BMS/controller thermal cut will trip.

So the *real* derestriction work is: raise the limiter clamp, **and** account for these physical ceilings (or the drive trips/stutters). The brand notes' "capability boundaries" sections are about exactly this.

---

## Related

- [[02-Analysis/Notes/VESC_Based]] — the open FOC reference (full control-loop config)
- [[02-Analysis/Notes/ASI_Accel]] — professional FOC + CANopen
- [[02-Analysis/Notes/VOTOL]] — trapezoidal vs FOC, J1939-ish
- [[05-Tools/Workflows/Static Analysis]] — finding the loop in firmware

## Tags

#reference #motor-control #foc #pmsm #bldc #ebike-firmware
