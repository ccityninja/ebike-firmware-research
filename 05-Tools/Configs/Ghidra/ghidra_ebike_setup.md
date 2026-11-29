---
title: "Ghidra Config for eBike Firmware"
status: draft
tags: [tool, config, ghidra]
architecture: "ARM Cortex-M (Thumb-2)"
purpose: "Ghidra analyzer + data types for eBike firmware"
date_created: "2026-11-28"
related:
  - "[[05-Tools/Workflows/Static Analysis]]"
  - "[[05-Tools/Workflows/Firmware Extraction]]"
  - "[[05-Tools/Scripts/find_ebike_functions.py]]"
---

# Ghidra Config for eBike Firmware

**A ready-to-load Ghidra setup: project, memory map, analyzers, and STM32 + eBike-specific structs.**

## Project setup

1. **New Project** → Non-Shared → Name: `eBike_RE`
2. **Import File** → firmware.bin
3. **Language**: `ARM:CORTEX:32:v7A` (Cortex-M3/M4) or `ARM:CORTEX:32:v6M` (Cortex-M0/M0+)
4. **Compiler**: `GCC` (most common) or `ARM` (Keil/IAR)
5. **Base Address**: firmware load address (e.g. `0x08000000` for STM32 flash)

> See [[05-Tools/Workflows/Static Analysis]] for the full per-chip language/base-address table (STM8, HCS12, 6502). The Ghidra Jython helper that auto-locates these structs lives at `05-Tools/Scripts/find_ebike_functions.py` (see [[05-Tools/Scripts/binwalk-extractor]] for the scripts-dir convention).

## Memory map (STM32F103 example)

| Block | Name | Start | Length | Perm |
|-------|------|-------|--------|------|
| Flash | FLASH | 0x08000000 | 0x20000 | R-X |
| Config | CONFIG | 0x0801C000 | 0x4000 | RW- |
| SRAM | SRAM | 0x20000000 | 0x5000 | RW- |
| Peripheral | PERIPH | 0x40000000 | 0x10000000 | RW- |
| System | SYSTEM | 0xE0000000 | 0x1000000 | RW- |

## Analyzer configuration

**Window → Configure Analyzer** → Enable:

- [x] **ARM Analyzer** (thumb mode detection)
- [x] **Function ID Analyzer** (recognize standard libs)
- [x] **Switch Analyzer** (jump tables)
- [x] **Stack Analysis** (variable recovery)
- [x] **Constant Propagation**
- [x] **Dead Code Elimination**

## Data types (Add via Data Type Manager)

### STM32 peripheral registers

```
STM32F103/
├── GPIO/ (GPIO_TypeDef: CRL CRH IDR ODR BSRR BRR LCKR)
├── TIM/  (TIM_TypeDef: CR1 CR2 SMCR DIER SR EGR CCMR1 CCMR2 CCER
│         CNT PSC ARR RCR CCR1..CCR4 BDTR DCR)
├── ADC/ USART/ I2C/ SPI/ CAN/ RCC/ FLASH/ DMA/ EXTI/ AFIO/ PWR/ BKP/ DBGMCU/
```

### eBike-specific structures

```c
// Config region (BBS02/BBSHD example)
typedef struct {
    uint8_t  speed_limit_kmh;        // 0x00
    uint8_t  reserved_01[3];
    uint16_t wheel_diameter_mm_x10;  // 0x04
    uint8_t  pas_levels[5];          // 0x06 - current % per level
    uint8_t  throttle_type;          // 0x0B - 0=thumb, 1=twist
    uint16_t current_limit_a_x10;    // 0x0C
    uint16_t voltage_cutoff_v_x10;   // 0x0E
    uint8_t  reserved_0F[...];
    uint16_t checksum;               // End
} BBS_Config_t;

// Motor state (runtime) — the FOC loop's working set
typedef struct {
    int16_t  iq_ref, id_ref;    // torque/flux current references
    int16_t  iq_meas, id_meas;  // measured d/q current
    int16_t  vq, vd;            // d/q voltage
    int16_t  theta_elec;        // electrical angle
    int16_t  speed_elec, speed_mech; // electrical / mechanical speed
    uint16_t pwm_duty_u, pwm_duty_v, pwm_duty_w;
    uint8_t  error_flags;       // overcurrent, overtemp...
    uint8_t  state;             // FOC state machine
} MotorState_t;

// BMS data
typedef struct {
    uint16_t pack_voltage_mv;
    int16_t  pack_current_ma;
    uint8_t  soc_percent, soh_percent;
    uint16_t cell_voltages[16];  // mV per cell
    uint8_t  temperatures[4];    // 0.1°C offset
    uint16_t protection_flags;
    uint16_t fet_status;
} BMS_Data_t;
```

The `MotorState_t` fields map directly to the FOC loop in [[06-Docs/Standards/Motor Control Theory]] — `iq_ref` is where the torque limit clamps.

## Tips

- **Thumb mode**: most Cortex-M firmware is Thumb-2; force disassembly `D` → set `T=1`.
- **Function detection**: press `F` on the reset vector (0x08000004) to start recursive analysis.
- **Strings**: search "speed", "limit", "throttle", "pas", "bms", "motor", "foc".
- **Cross-references**: `X` on interesting strings → find referencing functions.
- **Graph view**: `G` on a function → control-flow graph.
- **Decompiler**: `F5` → pseudo-C (rename vars with `L`).

## Related

- [[05-Tools/Workflows/Static Analysis]] — the per-chip Ghidra load table
- [[00-Meta/Templates/Firmware Analysis]] — the note template this feeds

> **Helper script:** `05-Tools/Scripts/find_ebike_functions.py` (Ghidra Jython) auto-finds speed_limiter/throttle/PAS/BMS/motor_control functions via string refs — load it inside Ghidra's Script Manager, not from the shell.

## Tags

#tool #config #ghidra #stm32 #cortex-m #data-types #analyzer #ebike-firmware
