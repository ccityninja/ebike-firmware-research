# eBike Firmware & Hardware Hacking — Research Vault

An openly published, source-cited research vault covering motor firmware, controller
hardware, and battery/charger protocols across 14 vendor ecosystems: 13 e-bike drive
systems plus Xiaomi/Ninebot consumer scooters.

The vault is written for **authorized security research on hardware you own** — it maps
the kill-chain (recon → teardown → extract → static RE → dynamic → persist), documents
per-brand unlock paths, and records which claims are proven versus still hypotheses.

> **Scope and intent.** Everything here is reverse-engineering research on devices the
> researcher owns or is authorized to test. Several notes describe defeating safety or
> anti-tamper interlocks (battery handshakes, speed limits, firmware signing). Those
> techniques are documented for research and repair, not as instructions for road use:
> derestricted e-bikes are illegal on public roads in most jurisdictions, and bypassing
> a battery BMS handshake can remove protections against over-current, over-temperature,
> and cell mismatch. Do not do either on a vehicle you ride on public roads or charge
> unattended.

## Start here

| Entry point | What it covers |
| --- | --- |
| [`index.md`](index.md) | Vault home — brand table and navigation |
| [`Master Playbook.md`](Master%20Playbook.md) | Single-page kill-chain, per-brand decision tree, dealer-access matrix, $0 toolchain |
| [`00-Meta/MOCs/Master Index.md`](00-Meta/MOCs/Master%20Index.md) | Full navigation map |
| [`02-Analysis/Notes/00-Index.md`](02-Analysis/Notes/00-Index.md) | Side-by-side comparison of all brands |

## Layout

```
00-Meta/     MOCs, note templates, conventions
02-Analysis/ per-brand research notes (firmware, protocols, unlock paths)
03-Hardware/ MCU pinouts and JTAG/SWD debug interfaces
05-Tools/    scripts, Ghidra/OpenOCD configs, gadgets, workflows
06-Docs/     standards (CAN, UDS, SBS), dealer-access paths, community index
tests/       unit tests for the Python tools
```

## Tools

| Script | Purpose |
| --- | --- |
| [`extract_firmware.py`](05-Tools/Scripts/extract_firmware.py) | binwalk wrapper: recursive extraction + entropy scan |
| [`find_ebike_functions.py`](05-Tools/Scripts/find_ebike_functions.py) | Ghidra Jython helper — locate limiter/throttle/PAS/BMS routines by string refs |
| [`patch_binary.py`](05-Tools/Scripts/patch_binary.py) | Apply byte/instruction/checksum patches from a YAML spec, with verification |
| [`check_wikilinks.py`](05-Tools/Scripts/check_wikilinks.py) | Validate every Obsidian wiki-style link in the vault |

`patch_binary.py` refuses to write output if any patch fails, if nothing was applied,
or if `--verify` cannot replay the patches against the original buffer.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install pytest pyyaml
pytest tests/ -q
python 05-Tools/Scripts/check_wikilinks.py
```

Optional, for instruction patching and disassembly: `keystone-engine`, `capstone`, `crcmod`.

CI runs the tests and the link check on every push and pull request.

## Conventions

- Every note carries YAML frontmatter (`title`, `vendor`, `mcu`, `bus`, `status`, `tags`).
- Claims are cited. Unproven offsets/keys are marked as hypotheses **with a measurement
  procedure**, never presented as fact.
- New notes start from a template in `00-Meta/Templates/`.

## License

MIT — see [LICENSE](LICENSE). Reuse with attribution.

---

## Complete file index

Every tracked file in the repository (86), grouped by directory. Each entry links directly to the file on GitHub.

### Root

| File | What it is |
|---|---|
| [`.gitignore`](.gitignore) | ignore rules for local scratch files |
| [`index.md`](index.md) | eBike Firmware Research |
| [`LICENSE`](LICENSE) | MIT license text |
| [`Master Playbook.md`](Master%20Playbook.md) | Master Playbook — eBike Firmware & Hardware Hacking |
| [`README.md`](README.md) | (this file) |

### .github & CI

| File | What it is |
|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | CI — pytest + wikilink check on every push/PR |

### 00-Meta — MOCs & templates

| File | What it is |
|---|---|
| [`Firmware Analysis.md`](00-Meta/MOCs/Firmware%20Analysis.md) | eBike Firmware Research — Firmware Analysis MOC |
| [`Hardware.md`](00-Meta/MOCs/Hardware.md) | eBike Firmware Research — Hardware MOC |
| [`Master Index.md`](00-Meta/MOCs/Master%20Index.md) | eBike Firmware Research — Master Index |
| [`Patches.md`](00-Meta/MOCs/Patches.md) | eBike Firmware Research — Patches MOC |
| [`Standards.md`](00-Meta/MOCs/Standards.md) | eBike Firmware Research — Standards & Documentation MOC |
| [`Tools Index.md`](00-Meta/MOCs/Tools%20Index.md) | eBike Firmware Research — Tools Index |
| [`Binary Patch.md`](00-Meta/Templates/Binary%20Patch.md) | Binary Patch: {{target_firmware}} - {{patch_type}} |
| [`Firmware Analysis.md`](00-Meta/Templates/Firmware%20Analysis.md) | Firmware Analysis: {{firmware_target}} |
| [`MCU Pinout.md`](00-Meta/Templates/MCU%20Pinout.md) | MCU Pinout: {{mcu_part}} |
| [`Protocol Specification.md`](00-Meta/Templates/Protocol%20Specification.md) | Protocol Specification: {{protocol_name}} |
| [`Tool Cheatsheet.md`](00-Meta/Templates/Tool%20Cheatsheet.md) | {{tool_name}} |
| [`Workflow.md`](00-Meta/Templates/Workflow.md) | Workflow: {{scenario}} |

### 02-Analysis — per-brand research

| File | What it is |
|---|---|
| [`00-Index.md`](02-Analysis/Notes/00-Index.md) | eBike Controller Firmware — Index & Cross-Platform Comparison |
| [`Ananda.md`](02-Analysis/Notes/Ananda.md) | Ananda (M60, M100, M129, M600) — Mid-Drive Controllers, CAN Frame IDs & Reverse-Engineering Status |
| [`ASI_Accel.md`](02-Analysis/Notes/ASI_Accel.md) | ASI / Accelerated Systems (BAC500, BAC800, BAC2000) — CANopen, BACDoor & Parameter Extraction |
| [`Bafang.md`](02-Analysis/Notes/Bafang.md) | Bafang eBike Motor Firmware & Hardware Hacking — Technical Reference |
| [`Bosch BES3 Transport Surface.md`](02-Analysis/Notes/Bosch%20BES3%20Transport%20Surface.md) | Bosch Smart System (BES3) — Transport Surface Map (verified 2026-11) |
| [`Bosch CAN Bitrate UDS.md`](02-Analysis/Notes/Bosch%20CAN%20Bitrate%20UDS.md) | Bosch BMS — CAN Bitrate & UDS Diagnostics (verified 2026-11) |
| [`Bosch.md`](02-Analysis/Notes/Bosch.md) | Bosch eBike Drive System — Firmware & Hardware Hacking Reference |
| [`Brose.md`](02-Analysis/Notes/Brose.md) | Brose eBike Drive System — Firmware & Hardware Hacking Reference |
| [`Kelly.md`](02-Analysis/Notes/Kelly.md) | Kelly Controls KLS / KBS / KEB — Broadcast CAN, KLS Config & Speed Limits |
| [`KT_Generic.md`](02-Analysis/Notes/KT_Generic.md) | KT / Kunteng & Generic S06S/S12S Controllers — Firmware, UART Protocol & Derestriction |
| [`Panasonic.md`](02-Analysis/Notes/Panasonic.md) | Panasonic GX / FIT — Firmware / Hardware / Bus Protocol Research |
| [`Phaserunner.md`](02-Analysis/Notes/Phaserunner.md) | Grin Phaserunner / Baserunner — ASI-based FOC Controller, CA3 Integration & Limits |
| [`Shimano.md`](02-Analysis/Notes/Shimano.md) | Shimano STEPS — Firmware / Hardware / Bus Protocol Research |
| [`TSDZ2.md`](02-Analysis/Notes/TSDZ2.md) | TSDZ2 (Tongsheng) — Firmware, Protocol & Derestriction Analysis |
| [`VESC_Based.md`](02-Analysis/Notes/VESC_Based.md) | VESC — Fully Open Motor Controller: Firmware, CAN Bus, Tooling & Configuration |
| [`VOTOL.md`](02-Analysis/Notes/VOTOL.md) | VOTOL / SIAECOSYS (EM-50S, EM-50-4P, EM-150, EM-200) — PC Software, CAN Debug & Limits |
| [`Xiaomi_Ninebot_Scooters.md`](02-Analysis/Notes/Xiaomi_Ninebot_Scooters.md) | Xiaomi / Ninebot / Segway & Consumer Scooters — BLE CFW, TEA/ECDSA Signing & Rental Brain-Swap |
| [`Yamaha.md`](02-Analysis/Notes/Yamaha.md) | Yamaha PWseries — Firmware / Hardware / Bus Protocol Research |

### 03-Hardware — pinouts & debug interfaces

| File | What it is |
|---|---|
| [`Nordic nRF52 SWD Pinout.md`](03-Hardware/JTAG/Nordic%20nRF52%20SWD%20Pinout.md) | Nordic nRF52 SWD Pinout |
| [`STM32 SWD Pinout.md`](03-Hardware/JTAG/STM32%20SWD%20Pinout.md) | STM32 SWD Pinout (Debug Interface) |
| [`GD32F303 Pinout.md`](03-Hardware/MCU/GD32F303%20Pinout.md) | GD32F303 Pinout |
| [`MC9S12X HCS12 Pinout.md`](03-Hardware/MCU/MC9S12X%20HCS12%20Pinout.md) | MC9S12X (HCS12) Pinout |
| [`Renesas M37512 Pinout.md`](03-Hardware/MCU/Renesas%20M37512%20Pinout.md) | Renesas M37512 Pinout |
| [`STM32F103xB Pinout.md`](03-Hardware/MCU/STM32F103xB%20Pinout.md) | STM32F103xB Pinout (Medium-density) |
| [`STM32F4 Pinout.md`](03-Hardware/MCU/STM32F4%20Pinout.md) | STM32F4 Pinout |
| [`STM8S105 S207 Pinout.md`](03-Hardware/MCU/STM8S105%20S207%20Pinout.md) | STM8S105 / STM8S207 Pinout |
| [`TMPM475 Pinout.md`](03-Hardware/MCU/TMPM475%20Pinout.md) | TMPM475 Pinout |

### 05-Tools — scripts, configs, gadgets, workflows

| File | What it is |
|---|---|
| [`bus-pirate.md`](05-Tools/Gadgets/bus-pirate.md) | Bus Pirate |
| [`logic-analyzer.md`](05-Tools/Gadgets/logic-analyzer.md) | Logic Analyzer (sigrok / PulseView) |
| [`OpenOCD.md`](05-Tools/Gadgets/OpenOCD.md) | OpenOCD |
| [`ST-Link.md`](05-Tools/Gadgets/ST-Link.md) | ST-Link |
| [`usb-can-adapter.md`](05-Tools/Gadgets/usb-can-adapter.md) | USB-CAN Adapter |
| [`binwalk-extractor.md`](05-Tools/Scripts/binwalk-extractor.md) | binwalk |
| [`bms-smbus-decoder.md`](05-Tools/Scripts/bms-smbus-decoder.md) | BMS / SMBus Sniffing |
| [`can-sniffer.md`](05-Tools/Scripts/can-sniffer.md) | SocketCAN + can-utils |
| [`check_wikilinks.py`](05-Tools/Scripts/check_wikilinks.py) | validate every Obsidian wiki-style link in the vault |
| [`extract_firmware.py`](05-Tools/Scripts/extract_firmware.py) | binwalk wrapper — recursive extraction + entropy scan |
| [`find_ebike_functions.py`](05-Tools/Scripts/find_ebike_functions.py) | Ghidra Jython helper — locate limiter/throttle/PAS/BMS routines |
| [`patch_binary.py`](05-Tools/Scripts/patch_binary.py) | apply byte/instruction/checksum patches from a YAML spec, with verification |
| [`stm32-flasher.md`](05-Tools/Scripts/stm32-flasher.md) | stm32flash |
| [`uart-baud-detector.md`](05-Tools/Scripts/uart-baud-detector.md) | UART Baud Detector |
| [`BMS Protocol Reverse Engineering.md`](05-Tools/Workflows/BMS%20Protocol%20Reverse%20Engineering.md) | Workflow — BMS Protocol Reverse Engineering |
| [`Dynamic Analysis.md`](05-Tools/Workflows/Dynamic%20Analysis.md) | Workflow — Dynamic Analysis (GDB / OpenOCD / CAN sniffing) |
| [`Firmware Extraction.md`](05-Tools/Workflows/Firmware%20Extraction.md) | Workflow — Firmware Extraction |
| [`Hardware Teardown.md`](05-Tools/Workflows/Hardware%20Teardown.md) | Workflow — Hardware Teardown |
| [`Initial Target Recon.md`](05-Tools/Workflows/Initial%20Target%20Recon.md) | Workflow: Initial Target Recon |
| [`Static Analysis.md`](05-Tools/Workflows/Static%20Analysis.md) | Workflow — Static Analysis (Ghidra / IDA) |
| [`TSDZ2 Firmware Flash via STLINK.md`](05-Tools/Workflows/TSDZ2%20Firmware%20Flash%20via%20STLINK.md) | Workflow — TSDZ2 Firmware Flash via ST-Link (OSF) |
| [`ghidra_ebike_setup.md`](05-Tools/Configs/Ghidra/ghidra_ebike_setup.md) | Ghidra Config for eBike Firmware |
| [`stm32f1x_stlink.cfg.md`](05-Tools/Configs/OpenOCD/stm32f1x_stlink.cfg.md) | OpenOCD Config: STM32F103 (Bafang BBS02/BBSHD, Tongsheng TSDZ2) |

### 06-Docs — standards, playbooks, community

| File | What it is |
|---|---|
| [`Community Resources.md`](06-Docs/Community/Community%20Resources.md) | Community Resources Index |
| [`BLE (Scooter App Channel).md`](06-Docs/Standards/BLE%20%28Scooter%20App%20Channel%29.md) | BLE — Bluetooth Low Energy (Scooter App Channel) |
| [`BMS Handshake Elimination.md`](06-Docs/Standards/BMS%20Handshake%20Elimination.md) | BMS / Charger Handshake Elimination — Master Playbook |
| [`CAN 2.0A-B Specification.md`](06-Docs/Standards/CAN%202.0A-B%20Specification.md) | CAN 2.0A/B Specification (ISO 11898) |
| [`CAN FD Specification.md`](06-Docs/Standards/CAN%20FD%20Specification.md) | CAN FD Specification (ISO 11898-1:2015) |
| [`Dealer Access — Free Path.md`](06-Docs/Standards/Dealer%20Access%20%E2%80%94%20Free%20Path.md) | Dealer Access — Free Path ($0) |
| [`Dealer Tool & Dongle Emulation.md`](06-Docs/Standards/Dealer%20Tool%20%26%20Dongle%20Emulation.md) | Dealer Tool & Dongle Emulation |
| [`Fault Injection & Voltage Glitching.md`](06-Docs/Standards/Fault%20Injection%20%26%20Voltage%20Glitching.md) | Fault Injection & Voltage Glitching |
| [`Firmware Signing (TEA ECDSA).md`](06-Docs/Standards/Firmware%20Signing%20%28TEA%20ECDSA%29.md) | Firmware Signing — TEA / ECDSA (Scooter CFW Gate) |
| [`ISO 11898.md`](06-Docs/Standards/ISO%2011898.md) | ISO 11898 (CAN) — Physical & Data-Link Overview |
| [`ISO 15765 (Diagnostics on CAN).md`](06-Docs/Standards/ISO%2015765%20%28Diagnostics%20on%20CAN%29.md) | ISO 15765 — Diagnostics on CAN (DoCAN) |
| [`Motor Control Theory.md`](06-Docs/Standards/Motor%20Control%20Theory.md) | Motor Control Theory — FOC / PMSM / BLDC |
| [`OTA Updates & Anti-Rollback.md`](06-Docs/Standards/OTA%20Updates%20%26%20Anti-Rollback.md) | OTA Updates & Anti-Rollback |
| [`Side-Channel Power Analysis.md`](06-Docs/Standards/Side-Channel%20Power%20Analysis.md) | Side-Channel Power Analysis (SPA / DPA) |
| [`Smart Battery System (SBS).md`](06-Docs/Standards/Smart%20Battery%20System%20%28SBS%29.md) | Smart Battery System (SBS) |
| [`SMBus 2.0-3.0.md`](06-Docs/Standards/SMBus%202.0-3.0.md) | SMBus 2.0 / 3.0 — the transport under SBS |
| [`UDS (ISO 14229).md`](06-Docs/Standards/UDS%20%28ISO%2014229%29.md) | UDS — Unified Diagnostic Services (ISO 14229) |

### tests

| File | What it is |
|---|---|
| [`test_patch_binary.py`](tests/test_patch_binary.py) | unit tests for the binary patcher |
