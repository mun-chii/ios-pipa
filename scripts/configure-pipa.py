#!/usr/bin/env python3
"""Set the values that differ between Xiaomi Pad 6 units: DRAM map, userdata window and touch panel.

  configure-pipa.py --ddr 8|16 --userdata-last-lba 0x... --panel tm|csot [--dry-run]

Take every value from the target tablet (README.md, "Узнать параметры планшета"). A wrong userdata window lets the
kernel write outside the partition, so the last LBA has no default and no capacity preset.

DRAM maps: 16 is the modded reference unit of xVanTuring/UniXNU-pipa; 8 was measured by EsaiJJ/UniXNU-pipa on an
8 GB / 256 GB unit. The first bank's size can depend on the installed ROM: compare it with /proc/device-tree/memory.
There is no measured 6 GB map.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# ddr: (dram_size = base to the end of the last bank, [(base, size), ...])
MAPS = {
    8: (0x200000000, [(0x80000000, 0x3bb00000), (0xc0000000, 0x1c0000000)]),
    16: (0x980000000, [(0x80000000, 0x37700000), (0xc0000000, 0x1c0000000), (0x800000000, 0x200000000)]),
}


def replace(text, pattern, value, count, what):
    text, found = re.subn(pattern, value, text, flags=re.M)
    if found != count:
        sys.exit(f'{what}: expected {count} match(es), found {found}; nothing was written')
    return text


def memory_nodes(banks):
    def cells(value):
        return f'0x{value >> 32:x} 0x{value & 0xffffffff:08x}'
    return '\n\n'.join(
        f'    memory@{base:x} {{\n        device_type = "memory";\n'
        f'        reg = <{cells(base)} {cells(size)}>;\n        status = "okay";\n    }};'
        for base, size in banks)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--ddr', type=int, choices=sorted(MAPS), required=True)
    parser.add_argument('--userdata-last-lba', type=lambda v: int(v, 0), required=True,
                        help='last 4096-byte LBA of the userdata GPT entry')
    parser.add_argument('--panel', choices=('tm', 'csot'), required=True)
    parser.add_argument('--root', type=Path, default=ROOT, help='tree to edit (default: this repository)')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    board_path, dts_path = args.root / 'board.toml', args.root / 'dts/pipa.dts'
    board, dts = board_path.read_text(), dts_path.read_text()
    first = int(re.search(r'^first_lba = (\S+)', board, re.M).group(1), 0)
    if args.userdata_last_lba <= first:
        sys.exit(f'--userdata-last-lba must be above first_lba {first:#x}')
    dram_size, banks = MAPS[args.ddr]
    board = replace(board, r'^last_lba = \S+', f'last_lba = {args.userdata_last_lba:#x}', 1, 'board.toml last_lba')
    board = replace(board, r'^dram_size = "[^"]+"', f'dram_size = "{dram_size:#x}"', 2, 'board.toml dram_size')
    # All memory nodes and the comments between them are one block; the comment above it is rewritten too.
    dts = replace(dts, r'(?:^    //[^\n]*\n)*(?:^    memory@[0-9a-f]+ \{\n(?:^        [^\n]*\n)+^    \};\n\n?)+',
                  f'    // {args.ddr} GB map written by scripts/configure-pipa.py; compare with the tablet\'s /memory.\n'
                  f'{memory_nodes(banks)}\n', 1, 'dts/pipa.dts memory nodes')
    size = (args.userdata_last_lba - first + 1) * 4096
    print(f'ddr {args.ddr} GB: dram_size {dram_size:#x}, {len(banks)} banks')
    print(f'userdata {first:#x}..{args.userdata_last_lba:#x}: {size / 1e9:.1f} GB')
    print(f'touch panel {args.panel}')
    if args.dry_run:
        print('dry run: nothing written')
        return
    board_path.write_text(board)
    dts_path.write_text(dts)
    (args.root / 'package/TouchPanel.txt').write_text(args.panel + '\n')


if __name__ == '__main__':
    main()
