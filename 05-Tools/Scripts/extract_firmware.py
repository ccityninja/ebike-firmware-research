#!/usr/bin/env python3
"""
Firmware extraction wrapper around binwalk.
Usage: python extract_firmware.py firmware.bin [-o output_dir] [--entropy] [--deep]

Deps: binwalk (sudo apt install binwalk)
"""

import argparse
import subprocess
import sys
from pathlib import Path


def run_binwalk(firmware_path: Path, output_dir: Path, entropy: bool = False) -> bool:
    cmd = ["binwalk", "-Me", "--directory", str(output_dir), str(firmware_path)]
    if entropy:
        cmd.insert(1, "-E")
    print(f"[+] Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[!] binwalk stderr: {result.stderr}")
    return result.returncode == 0


def find_firmware_images(extract_dir: Path):
    images = []
    for ext in ["*.bin", "*.img", "*.elf", "*.hex", "*.fw", "*.enc"]:
        images.extend(extract_dir.rglob(ext))
    return images


def main():
    ap = argparse.ArgumentParser(description="Firmware extraction wrapper")
    ap.add_argument("firmware")
    ap.add_argument("-o", "--output", default="./extracted")
    ap.add_argument("--entropy", action="store_true")
    ap.add_argument("--deep", action="store_true")
    args = ap.parse_args()

    fw = Path(args.firmware).resolve()
    if not fw.exists():
        print(f"[!] File not found: {fw}"); sys.exit(1)
    out = Path(args.output).resolve(); out.mkdir(parents=True, exist_ok=True)

    print(f"[+] Extracting {fw.name} -> {out}")
    if not run_binwalk(fw, out, args.entropy):
        print("[!] Extraction failed"); sys.exit(1)

    if args.deep:
        for img in find_firmware_images(out):
            if img.name == fw.name:
                continue
            print(f"[+] Deep extracting: {img}")
            run_binwalk(img, out / f"{img.stem}_extracted", args.entropy)

    print(f"[+] Done. Output: {out}")


if __name__ == "__main__":
    main()
