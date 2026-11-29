---
title: "OpenOCD"
status: draft
tags: [tool, cheatsheet, reference, debug, swd, jtag]
tool_name: "OpenOCD"
category: "Debugging / Flashing"
platform: "Linux"
install: "sudo apt install openocd"
repo: "https://github.com/openocd-org/openocd"
docs: "https://openocd.org/doc/html/"
---

# OpenOCD

**Category:** Debugging / Flashing | **Platform:** Linux
**Install:** `sudo apt install openocd`
**Repo:** https://github.com/openocd-org/openocd
**Docs:** https://openocd.org/doc/html/

OpenOCD is the Swiss-army debug/flash tool for ARM (and other) targets. Use it for
anything ST-Link's simple `st-flash` can't do — read protection unlock, connect-under-reset,
flash banks, GDB server with hardware breakpoints, and scripting.

## Quick Reference

| Task | Command |
|------|---------|
| Start GDB server | `openocd -f interface/stlink.cfg -f target/stm32f1x.cfg` |
| Dump flash via OpenOCD | `openocd ... -c "init; halt; dump_image dump.bin 0x08000000 0x10000; exit"` |
| Unlock RDP (erases flash) | `openocd ... -c "init; halt; stm32f1x unlock 0; reset halt; exit"` |
| Program flash | `openocd ... -c "init; halt; program fw.bin 0x08000000 verify reset exit"` |
| Mass erase | `openocd ... -c "init; halt; flash erase_sector 0 0 last; exit"` |
| Read option bytes | `openocd ... -c "init; halt; stm32f1x options_read 0; exit"` |

## Common Flags

| Flag | Description |
|------|-------------|
| `-f interface/<cfg>.cfg` | Adapter config (stlink, jlink, cmsis-dap, etc.) |
| `-f target/<cfg>.cfg` | Target chip config (stm32f1x, stm32f4x, nrf52, etc.) |

Saved config in this vault: [[05-Tools/Configs/OpenOCD/stm32f1x_stlink.cfg]].
| `-c "<command>"` | Run a command (repeatable) |
| `-s <dir>` | Search dir for config scripts |
| `-d0 .. -d3` | Debug verbosity (3 = chatty) |

## Workflow Examples

### Example 1: Full dump of an unprotected STM32

```bash
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
  -c "init; halt; dump_image bafang_dump.bin 0x08000000 0x10000; exit"
```

### Example 2: Connect-under-reset (target holds SWD pins)

```bash
# Create a config that asserts reset while connecting
cat > connect_rst.cfg <<'EOF'
adapter speed 480
reset_config srst_only srst_nogate connect_assert_srst
EOF
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -f connect_rst.cfg
```

### Example 3: GDB attach and inspect

```bash
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg &   # starts :3333
arm-none-eabi-gdb firmware.elf
(gdb) target remote :3333
(gdb) monitor reset halt
(gdb) x/32bx 0x08000000     # dump vector table
(gdb) info registers
```

## Tips & Gotchas

- **RDP level 1 (read protection)** is the #1 blocker on commercial e-bike MCUs. Unlocking
  to level 0 *mass-erases* — you lose the firmware. Recovery requires glitching or a
  bootloader/DFU hole.
- **STM32F1 option bytes** control RDP + write protection: `stm32f1x options_read 0` and
  `options_write 0 <value>`.
- **Interface speed:** flaky clones need `adapter speed 480` (kHz). Genuine v2/v3 handle 4MHz.
- **nRF52 / Nordic:** use `target/nrf52.cfg` and `nrf5 mass_erase` — Nordic chips have their own
  protection (APPROTECT) that permanently locks when set.
- **Connect-under-reset** is required when the firmware repurposes SWD pins as GPIO.

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[05-Tools/Gadgets/ST-Link]]
- [[03-Hardware/JTAG/STM32 SWD Pinout]]

## Tags

#tool #debug #swd #jtag #openocd #cheatsheet
