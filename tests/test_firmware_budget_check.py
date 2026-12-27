import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import firmware_budget_check as budget


def _build_synthetic_elf32(sections: list[tuple[int, int, int]]) -> bytes:
    """Build a minimal ELF32 LE file with given (sh_flags, sh_addr, sh_size) sections."""
    ehdr_size = 52
    shdr_size = 40
    e_shoff = ehdr_size
    e_shnum = len(sections)

    ehdr = bytearray(ehdr_size)
    ehdr[:4] = b"\x7fELF"
    ehdr[4] = 1  # ELFCLASS32
    ehdr[5] = 1  # ELFDATA2LSB
    ehdr[6] = 1  # EV_CURRENT
    struct.pack_into("<I", ehdr, 32, e_shoff)
    struct.pack_into("<HHH", ehdr, 46, shdr_size, e_shnum, 0)

    shdrs = bytearray()
    for sh_flags, sh_addr, sh_size in sections:
        sh = struct.pack(
            "<IIIIIIIIII",
            0,         # sh_name
            1,         # sh_type (SHT_PROGBITS)
            sh_flags,
            sh_addr,
            ehdr_size,
            sh_size,
            0,         # sh_link
            0,         # sh_info
            4,         # sh_addralign
            0,         # sh_entsize
        )
        shdrs.extend(sh)
    return bytes(ehdr) + bytes(shdrs)


class FirmwareBudgetCheckTests(unittest.TestCase):
    def test_parse_elf32_regions_exact_accounting(self):
        elf_bytes = _build_synthetic_elf32(
            [
                (0x2, 0x62FC0400, 100000),  # ram
                (0x2, 0x62FD8AA0, 128000),  # ram
                (0x2, 0x22FC0400, 3668),    # ram_nocache
                (0x2, 0xA0001800, 900000),  # rom
                (0x0, 0x62FC0400, 999999),  # non-ALLOC debug section ignored
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            elf_path = Path(tmp) / "fw.elf"
            elf_path.write_bytes(elf_bytes)
            regions = budget.parse_elf32_regions(elf_path)
            self.assertEqual(regions["ram"], 228000)
            self.assertEqual(regions["ram_nocache"], 3668)
            self.assertEqual(regions["rom"], 900000)

    def test_check_budgets_pass_and_fail_conditions(self):
        elf_bytes = _build_synthetic_elf32(
            [
                (0x2, 0x62FC0400, 228000),
                (0x2, 0x22FC0400, 4096),
                (0x2, 0xA0001800, 950000),
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            elf_path = root / "fw.elf"
            bin_path = root / "fw.bin"
            build_dir = root / "build"
            build_dir.mkdir()
            elf_path.write_bytes(elf_bytes)
            bin_path.write_bytes(b"\x00" * 1024)
            (build_dir / "usb_audio.c.su").write_text(
                "D:/repo/firmware/src/usb_audio.c:451:13:audio_task\t240\tstatic\n"
                "D:/repo/src/core/audio_pacer.c:40:1:dongle_audio_pacer_step\t96\tstatic\n"
                "D:/repo/third_party/opus/big.c:10:1:third_party_big\t4096\tstatic\n",
                encoding="utf-8",
            )

            failures, report = budget.check_budgets(
                elf_path=elf_path, bin_path=bin_path, build_dir=build_dir
            )
            self.assertEqual(failures, [])
            self.assertTrue(report["passed"])
            self.assertEqual(len(report["top_stacks"]), 2)  # third_party excluded

            # Exceed RAM budget
            failures_ram, _ = budget.check_budgets(
                elf_path=elf_path, max_ram_bytes=200000
            )
            self.assertTrue(any("ram " in f for f in failures_ram))

            # Exceed .bin slot-0 limit
            failures_bin, _ = budget.check_budgets(
                elf_path=elf_path, bin_path=bin_path, max_bin_bytes=512
            )
            self.assertTrue(any("bin " in f for f in failures_bin))

            # Reject oversized stack frame and dynamic stack
            (build_dir / "bluetooth.c.su").write_text(
                "D:/repo/firmware/src/bluetooth.c:100:1:huge_fn\t2560\tstatic\n"
                "D:/repo/firmware/main.c:20:1:dyn_fn\t64\tdynamic\n",
                encoding="utf-8",
            )
            failures_su, _ = budget.check_budgets(
                elf_path=elf_path, bin_path=bin_path, build_dir=build_dir
            )
            self.assertTrue(any("huge_fn" in f for f in failures_su))
            self.assertTrue(any("dyn_fn" in f for f in failures_su))


if __name__ == "__main__":
    unittest.main()
