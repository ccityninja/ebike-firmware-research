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
