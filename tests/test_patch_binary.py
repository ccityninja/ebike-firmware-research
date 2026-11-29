"""Unit tests for 05-Tools/Scripts/patch_binary.py.

Run from the repository root:
    python -m pytest tests/ -q

Keystone/Capstone tests skip automatically when those wheels are absent; the
byte-patch and checksum paths have no third-party dependencies.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "05-Tools" / "Scripts" / "patch_binary.py"


def load_module():
    spec = importlib.util.spec_from_file_location("patch_binary", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["patch_binary"] = module
    spec.loader.exec_module(module)
    return module


pb = load_module()


@pytest.fixture()
def firmware(tmp_path):
    path = tmp_path / "fw.bin"
    path.write_bytes(bytes(range(64)))
    return path


def test_byte_patch_changes_only_target_bytes(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert patcher.apply_byte_patch(0x10, b"\xde\xad")
    assert patcher.data[0x10:0x12] == b"\xde\xad"
    assert patcher.data[:0x10] == firmware.read_bytes()[:0x10]


def test_byte_patch_rejects_out_of_range(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert not patcher.apply_byte_patch(0x3F, b"\x01\x02")
    assert not patcher.apply_byte_patch(-1, b"\x01")


def test_verify_replays_against_original(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert patcher.apply_byte_patch(0x04, b"\xaa\xbb")
    assert patcher.verify_patches()


def test_verify_catches_overwritten_patch(firmware):
    """A later patch covering an earlier one must fail verification."""
    patcher = pb.BinaryPatcher(firmware)
    assert patcher.apply_byte_patch(0x04, b"\xaa\xbb")
    # Overwrite the same range directly, bypassing the patch log.
    patcher.data[0x04:0x06] = b"\x00\x00"
    assert not patcher.verify_patches()


def test_sum8_checksum(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert patcher.calculate_checksum(0, 4, "sum8") == sum(range(4))


def test_checksum_from_original_ignores_patches(firmware):
    patcher = pb.BinaryPatcher(firmware)
    before = patcher.calculate_checksum(0, 8, "xor8", from_original=True)
    patcher.apply_byte_patch(0, b"\xff\xff")
    after = patcher.calculate_checksum(0, 8, "xor8", from_original=True)
    assert before == after
    assert patcher.calculate_checksum(0, 8, "xor8") != before


def test_unknown_algorithm_returns_none(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert patcher.calculate_checksum(0, 4, "nonsense") is None
    assert not patcher.patch_checksum(0, 0, 4, "nonsense")


def test_checksum_patch_writes_little_endian(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert patcher.patch_checksum(0x20, 0x20 + 2, 0x30, "sum16", size=2)
    written = int.from_bytes(patcher.data[0x20:0x22], "little")
    assert written == patcher.calculate_checksum(0x22, 0x30, "sum16")


@pytest.mark.skipif(not pb.KEYSTONE_AVAILABLE, reason="keystone-engine not installed")
def test_instruction_patch_rejects_misaligned_thumb(firmware):
    patcher = pb.BinaryPatcher(firmware)
    assert not patcher.apply_instruction_patch(0x05, "nop", thumb=True)
