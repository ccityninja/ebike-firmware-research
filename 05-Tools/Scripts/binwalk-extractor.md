---
title: "binwalk"
status: draft
tags: [tool, cheatsheet, reference, firmware, extraction]
tool_name: "binwalk"
category: "Firmware Extraction"
platform: "Linux"
install: "sudo apt install binwalk"
repo: "https://github.com/ReFirmLabs/binwalk"
docs: "https://github.com/ReFirmLabs/binwalk/wiki"
---

# binwalk

**Category:** Firmware Extraction | **Platform:** Linux
**Install:** `sudo apt install binwalk` (v2; v3 is `pip install binwalk`)
**Repo:** https://github.com/ReFirmLabs/binwalk
**Docs:** https://github.com/ReFirmLabs/binwalk/wiki

binwalk scans a firmware blob for embedded file signatures (filesystems, compression,
executables, archives) and extracts them. First stop for any dumped e-bike firmware image.

## Quick Reference

| Task | Command |
|------|---------|
| Scan for embedded files | `binwalk firmware.bin` |
| Extract everything | `binwalk -e firmware.bin` |
| Recursive extract | `binwalk -Me firmware.bin` |
| Show entropy | `binwalk -E firmware.bin` |
| List signatures | `binwalk -l` |
| Extract a specific offset | `binwalk -D '<sig>' firmware.bin` |

## Common Flags

| Flag | Description |
|------|-------------|
| `-e` | Extract recognized files to `_firmware.bin.extracted/` |
| `-M` | Recursive extraction (extract the extracted) |
| `-E` | Entropy analysis (identify compressed vs plaintext regions) |
| `-l` | List all signature definitions |
| `-D '<type>'` | Extract only matching type (e.g. `-D 'squashfs'`) |
| `-dd` | Extract and delete carving data |

## Workflow Examples

### Example 1: Analyze a dumped e-bike controller firmware

```bash
binwalk bafang_m620.bin
# 0x00000000  CRC32 ...
# 0x00001000  LZMA compressed data ...
# 0x0003F000  SHA256 hash ...
# ...

binwalk -Me bafang_m620.bin
tree _bafang_m620.bin.extracted/
```

### Example 2: Entropy check — find where code vs data lives

```bash
binwalk -E bafang_m620.bin
# High entropy (~1.0) = compressed/encrypted blocks
# Low entropy = code/data, strings will show
```

### Example 3: Carve strings from the raw image

```bash
strings -n 8 bafang_m620.bin > strings.txt
grep -iE "speed|limit|kmh|bms|uart|can|pass|key|unlock" strings.txt
```

## Tips & Gotchas

- **binwalk is not a disassembler** — it finds *contained* files. For bare-metal MCU firmware
  (no filesystem, just a raw vector table + code) there is often nothing to "extract";
  go straight to Ghidra/IDA with the correct load address (usually `0x08000000` for STM32).
- **Entropy is your friend:** a mostly-uniform high-entropy region = encrypted firmware
  (Bosch/Shimano/Brose). No binwalk magic will crack that; you need the key or a glitch.
- **v2 vs v3:** Ubuntu ships binwalk v2 (`binwalk` command). v3 (`pip install binwalk`) is a
  rewrite with a different CLI (`binwalk --help`).
- **Carving false positives** are common — verify with `file` on extracted blobs.

## Related Notes

- [[00-Meta/MOCs/Tools Index]]
- [[05-Tools/Workflows/Firmware Extraction]]

## Tags

#tool #firmware #extraction #binwalk #cheatsheet
