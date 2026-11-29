#!/usr/bin/env python3
"""
Binary patching tool for eBike firmware.
Supports: byte patches, instruction patches (Keystone), checksum recalculation.
Usage: python patch_binary.py firmware.bin patches.yaml -o patched.bin

Deps: pip install keystone-engine capstone crcmod pyyaml
"""

import argparse
import sys
import hashlib
from pathlib import Path

# PyYAML is only needed by the CLI entry point (it parses the patch file), not
# by the BinaryPatcher class itself — keep it optional so the module can be
# imported and unit-tested without the dependency.
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

try:
    from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB, KS_MODE_ARM
    KEYSTONE_AVAILABLE = True
except ImportError:
    KEYSTONE_AVAILABLE = False

try:
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM
    CAPSTONE_AVAILABLE = True
except ImportError:
    CAPSTONE_AVAILABLE = False

try:
    import crcmod
    CRCMOD_AVAILABLE = True
except ImportError:
    CRCMOD_AVAILABLE = False


class BinaryPatcher:
    def __init__(self, firmware_path: Path):
        self.data = bytearray(firmware_path.read_bytes())
        # Immutable copy of the input: verification must compare against the
        # buffer as it was *before* any patch, not against the patched result.
        self.original = bytes(self.data)
        self.original_hash = hashlib.sha256(self.original).hexdigest()
        self.patches_applied = []

        if CAPSTONE_AVAILABLE:
            self.md_thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
            self.md_arm = Cs(CS_ARCH_ARM, CS_MODE_ARM)
        if KEYSTONE_AVAILABLE:
            self.ks_thumb = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
            self.ks_arm = Ks(KS_ARCH_ARM, KS_MODE_ARM)

    def apply_byte_patch(self, offset: int, new_bytes: bytes, description: str = "") -> bool:
        if offset < 0 or offset + len(new_bytes) > len(self.data):
            print(f"[!] Invalid offset {offset:#x} for {len(new_bytes)} bytes")
            return False
        old_bytes = bytes(self.data[offset:offset + len(new_bytes)])
        self.data[offset:offset + len(new_bytes)] = new_bytes
        self.patches_applied.append({
            "type": "bytes", "offset": offset,
            "old": old_bytes.hex(), "new": new_bytes.hex(), "description": description,
        })
        print(f"[+] Patched {offset:#x}: {old_bytes.hex()} -> {new_bytes.hex()}  ({description})")
        return True

    def apply_instruction_patch(self, offset: int, asm: str, thumb: bool = True, description: str = "") -> bool:
        if not KEYSTONE_AVAILABLE:
            print("[!] Keystone not available"); return False
        alignment = 2 if thumb else 4
        if offset % alignment != 0:
            print(f"[!] Offset {offset:#x} is not {alignment}-byte aligned for {'Thumb' if thumb else 'ARM'}")
            return False
        ks = self.ks_thumb if thumb else self.ks_arm
        try:
            encoding, _ = ks.asm(asm, addr=offset)
            return self.apply_byte_patch(offset, bytes(encoding), f"{description} [{asm}]")
        except Exception as e:
            print(f"[!] Assembly failed: {e}"); return False

    def calculate_checksum(self, start: int, end: int, algorithm: str = "crc16",
                           from_original: bool = False):
        """Return the checksum, or None when the algorithm's dependency is missing.

        Returning 0 on a missing dependency would silently write a plausible but
        wrong checksum, so failures are explicit instead.
        """
        if start < 0 or end > len(self.data) or start > end:
            print(f"[!] Invalid checksum range {start:#x}..{end:#x}")
            return None
        buf = self.original if from_original else bytes(self.data)
        if algorithm == "crc16":
            if not CRCMOD_AVAILABLE:
                print("[!] crcmod not available (pip install crcmod)"); return None
            crc16 = crcmod.mkCrcFun(0x11021, initCrc=0xFFFF, xorOut=0x0000)
            return crc16(buf[start:end])
        elif algorithm == "crc32":
            import binascii
            return binascii.crc32(buf[start:end]) & 0xFFFFFFFF
        elif algorithm == "sum8":
            return sum(buf[start:end]) & 0xFF
        elif algorithm == "sum16":
            return sum(buf[start:end]) & 0xFFFF
        elif algorithm == "xor8":
            r = 0
            for b in buf[start:end]:
                r ^= b
            return r
        else:
            print(f"[!] Unknown algorithm: {algorithm}"); return None

    def patch_checksum(self, checksum_offset: int, data_start: int, data_end: int,
                       algorithm: str = "crc16", size: int = 2, description: str = "",
                       from_original: bool = False) -> bool:
        checksum = self.calculate_checksum(data_start, data_end, algorithm, from_original)
        if checksum is None:
            return False
        if size == 1:
            new_bytes = bytes([checksum & 0xFF])
        elif size == 2:
            new_bytes = checksum.to_bytes(2, 'little')
        elif size == 4:
            new_bytes = checksum.to_bytes(4, 'little')
        else:
            print(f"[!] Invalid checksum size: {size}"); return False
        return self.apply_byte_patch(checksum_offset, new_bytes, f"{description} (checksum {algorithm})")

    def verify_patches(self) -> bool:
        """Replay every recorded patch onto the original buffer and compare.

        Comparing against the live buffer would be circular — it only proves the
        bytes still hold what was just written. Replaying from `original` proves
        the patch actually produced the result, and catches a patch silently
        overwritten by a later one.
        """
        print("[+] Verifying patches against the original buffer...")
        expected = bytearray(self.original)
        for p in self.patches_applied:
            new = bytes.fromhex(p["new"])
            off = p["offset"]
            if off + len(new) > len(expected):
                print(f"[!] Patch at {off:#x} extends past end of buffer")
                return False
            expected[off:off + len(new)] = new
        for p in self.patches_applied:
            off = p["offset"]
            new = bytes.fromhex(p["new"])
            actual = bytes(self.data[off:off + len(new)])
            if actual != new:
                print(f"[!] Verification failed at {off:#x}: expected {new.hex()}, got {actual.hex()}")
                return False
        if bytes(expected) != bytes(self.data):
            diff = next(i for i in range(len(expected)) if expected[i] != self.data[i])
            print(f"[!] Buffer differs from the replayed expectation at {diff:#x}")
            return False
        print(f"[+] All {len(self.patches_applied)} patches verified")
        return True

    def save(self, output_path: Path) -> bool:
        output_path.write_bytes(self.data)
        new_hash = hashlib.sha256(self.data).hexdigest()
        print(f"[+] Saved: {output_path}")
        print(f"    Original SHA256: {self.original_hash}")
        print(f"    Patched  SHA256: {new_hash}")
        return True

    def print_report(self):
        print("\n=== PATCH REPORT ===")
        for i, p in enumerate(self.patches_applied, 1):
            print(f"{i}. {p['type'].upper()} @ {p['offset']:#x}")
            print(f"   Old: {p['old']}\n   New: {p['new']}")
            if p['description']:
                print(f"   Desc: {p['description']}")


def main():
    ap = argparse.ArgumentParser(description="Binary patching for eBike firmware")
    ap.add_argument("firmware"); ap.add_argument("patches")
    ap.add_argument("-o", "--output")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()

    fw = Path(args.firmware).resolve(); pc = Path(args.patches).resolve()
    if not YAML_AVAILABLE:
        print("[!] PyYAML required (pip install pyyaml)"); sys.exit(1)
    if not fw.exists(): print(f"[!] Firmware not found: {fw}"); sys.exit(1)
    if not pc.exists(): print(f"[!] Patches file not found: {pc}"); sys.exit(1)
    out = Path(args.output).resolve() if args.output else fw.with_stem(f"{fw.stem}_patched")

    patches_data = yaml.safe_load(pc.read_text())
    patcher = BinaryPatcher(fw)

    failures = 0
    for patch in patches_data.get("patches", []):
        ptype = patch.get("type", "bytes"); desc = patch.get("description", "")
        if ptype == "bytes":
            ok = patcher.apply_byte_patch(patch["offset"], bytes.fromhex(patch["bytes"]), desc)
        elif ptype == "instruction":
            ok = patcher.apply_instruction_patch(patch["offset"], patch["asm"], patch.get("thumb", True), desc)
        elif ptype == "checksum":
            ok = patcher.patch_checksum(patch["checksum_offset"], patch["data_start"], patch["data_end"],
                                        patch.get("algorithm", "crc16"), patch.get("size", 2), desc,
                                        patch.get("from_original", False))
        else:
            print(f"[!] Unknown patch type: {ptype}"); ok = False
        if not ok:
            failures += 1

    if failures:
        print(f"[!] {failures} patch(es) failed — nothing written")
        sys.exit(1)
    if not patcher.patches_applied:
        print("[!] No patches applied — nothing written")
        sys.exit(1)

    if args.verify and not patcher.verify_patches():
        print("[!] Verification failed — nothing written")
        sys.exit(1)
    patcher.print_report(); patcher.save(out)


if __name__ == "__main__":
    main()
