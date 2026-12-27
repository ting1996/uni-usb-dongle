#!/usr/bin/env python3
"""Check BL616 firmware ELF memory regions, slot-0 binary size, and .su stack usage."""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any

ELF_MAGIC = b"\x7fELF"
ELFCLASS32 = 1
ELFDATA2LSB = 1
SHF_ALLOC = 0x2

BL616_REGIONS: tuple[tuple[str, int, int], ...] = (
    ("ram", 0x62FC0400, 0x63028000),
    ("ram_nocache", 0x22FC0400, 0x23028000),
    ("rom", 0xA0001800, 0xA0401800),
)

PROJECT_PATH_MARKERS = ("/firmware/src/", "/src/core/")
PROJECT_PATH_SUFFIXES = ("/firmware/main.c",)


def parse_elf32_regions(elf_path: Path) -> dict[str, int]:
    """Sum SHF_ALLOC section sizes per BL616 memory region from an ELF32 LE file."""
    data = elf_path.read_bytes()
    if len(data) < 52 or data[:4] != ELF_MAGIC:
        raise ValueError(f"{elf_path}: not a valid ELF file")
    if data[4] != ELFCLASS32 or data[5] != ELFDATA2LSB:
        raise ValueError(f"{elf_path}: expected 32-bit little-endian ELF")

    e_shoff = struct.unpack_from("<I", data, 32)[0]
    e_shentsize, e_shnum = struct.unpack_from("<HH", data, 46)
    if e_shoff == 0 or e_shnum == 0 or e_shentsize < 40:
        raise ValueError(f"{elf_path}: missing section header table")

    totals = {name: 0 for name, _start, _end in BL616_REGIONS}
    for idx in range(e_shnum):
        off = e_shoff + idx * e_shentsize
        if off + 40 > len(data):
            raise ValueError(f"{elf_path}: truncated section header {idx}")
        _sh_name, _sh_type, sh_flags, sh_addr, _sh_offset, sh_size = struct.unpack_from(
            "<IIIIII", data, off
        )
        if not (sh_flags & SHF_ALLOC) or sh_size == 0:
            continue
        for name, start, end in BL616_REGIONS:
            if start <= sh_addr < end:
                totals[name] += sh_size
                break
    return totals


def _is_project_source(src_path: str) -> bool:
    norm = src_path.replace("\\", "/").lower()
    if any(marker in norm for marker in PROJECT_PATH_MARKERS):
        return True
    return any(norm.endswith(suffix) for suffix in PROJECT_PATH_SUFFIXES)


def parse_su_files(build_dir: Path) -> list[dict[str, Any]]:
    """Parse GCC -fstack-usage (.su) files under build_dir for project sources."""
    entries: list[dict[str, Any]] = []
    for su_path in sorted(build_dir.rglob("*.su")):
        try:
            text = su_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or "\t" not in line:
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            loc, size_str, qual = parts[0], parts[1], parts[2]
            # Format: <file>:<line>:<col>:<func>
            loc_parts = loc.rsplit(":", 3)
            if len(loc_parts) != 4:
                continue
            src_file, line_no, _col, func_name = loc_parts
            if not _is_project_source(src_file):
                continue
            try:
                stack_bytes = int(size_str)
            except ValueError:
                continue
            entries.append(
                {
                    "file": src_file.replace("\\", "/"),
                    "line": int(line_no) if line_no.isdigit() else 0,
                    "func": func_name,
                    "bytes": stack_bytes,
                    "qual": qual,
                }
            )
    entries.sort(key=lambda item: item["bytes"], reverse=True)
    return entries


def check_budgets(
    *,
    elf_path: Path,
    bin_path: Path | None = None,
    build_dir: Path | None = None,
    max_ram_bytes: int = 237568,
    max_nocache_bytes: int = 16384,
    max_rom_bytes: int = 2097152,
    max_bin_bytes: int = 2097152,
    max_func_stack: int = 2048,
) -> tuple[list[str], dict[str, Any]]:
    """Evaluate all configured firmware size and stack budgets."""
    failures: list[str] = []
    regions = parse_elf32_regions(elf_path)
    report: dict[str, Any] = {"regions": regions}

    if regions["ram"] > max_ram_bytes:
        failures.append(f"ram {regions['ram']} B > limit {max_ram_bytes} B")
    if regions["ram_nocache"] > max_nocache_bytes:
        failures.append(f"ram_nocache {regions['ram_nocache']} B > limit {max_nocache_bytes} B")
    if regions["rom"] > max_rom_bytes:
        failures.append(f"rom {regions['rom']} B > limit {max_rom_bytes} B")

    if bin_path is not None:
        bin_size = bin_path.stat().st_size if bin_path.is_file() else 0
        report["bin_bytes"] = bin_size
        if bin_size == 0:
            failures.append(f"binary missing or empty: {bin_path}")
        elif bin_size > max_bin_bytes:
            failures.append(f"bin {bin_size} B > slot 0 limit {max_bin_bytes} B")

    if build_dir is not None:
        su_entries = parse_su_files(build_dir)
        report["top_stacks"] = su_entries[:10]
        for entry in su_entries:
            if "dynamic" in entry["qual"]:
                failures.append(
                    f"dynamic stack frame in {entry['func']} ({entry['file']}:{entry['line']}, qual={entry['qual']})"
                )
            elif entry["bytes"] > max_func_stack:
                failures.append(
                    f"stack frame {entry['bytes']} B > limit {max_func_stack} B in "
                    f"{entry['func']} ({entry['file']}:{entry['line']})"
                )

    report["passed"] = len(failures) == 0
    report["failures"] = failures
    return failures, report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", required=True, type=Path, help="Path to BL616 ELF32 file")
    parser.add_argument("--bin", type=Path, default=None, help="Optional path to slot-0 .bin file")
    parser.add_argument("--build-dir", type=Path, default=None, help="Optional build directory containing .su files")
    parser.add_argument("--max-ram-bytes", type=int, default=237568, help="Max BL616 ram bytes (default: 237568)")
    parser.add_argument("--max-nocache-bytes", type=int, default=16384, help="Max ram_nocache bytes (default: 16384)")
    parser.add_argument("--max-rom-bytes", type=int, default=2097152, help="Max rom bytes (default: 2097152)")
    parser.add_argument("--max-bin-bytes", type=int, default=2097152, help="Max slot-0 .bin bytes (default: 2097152)")
    parser.add_argument("--max-func-stack", type=int, default=2048, help="Max per-function stack bytes (default: 2048)")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    failures, report = check_budgets(
        elf_path=args.elf,
        bin_path=args.bin,
        build_dir=args.build_dir,
        max_ram_bytes=args.max_ram_bytes,
        max_nocache_bytes=args.max_nocache_bytes,
        max_rom_bytes=args.max_rom_bytes,
        max_bin_bytes=args.max_bin_bytes,
        max_func_stack=args.max_func_stack,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        r = report["regions"]
        print(
            f"[BUDGET] ram={r['ram']}/{args.max_ram_bytes} B "
            f"ram_nocache={r['ram_nocache']}/{args.max_nocache_bytes} B "
            f"rom={r['rom']}/{args.max_rom_bytes} B"
        )
        if "bin_bytes" in report:
            print(f"[BUDGET] bin={report['bin_bytes']}/{args.max_bin_bytes} B")
        if "top_stacks" in report and report["top_stacks"]:
            print("[BUDGET] Top app stack frames:")
            for item in report["top_stacks"][:5]:
                print(f"  - {item['bytes']:4d} B ({item['qual']}) {item['func']} [{item['file']}:{item['line']}]")
        if failures:
            for msg in failures:
                print(f"[BUDGET] FAIL: {msg}", file=sys.stderr)
        else:
            print("[BUDGET] PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
