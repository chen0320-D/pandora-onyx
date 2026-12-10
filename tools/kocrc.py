#!/usr/bin/env python3
"""对比 .ko 的 __versions 符号 CRC 与手机内核基准表。

用法: kocrc.py <module.ko> <baseline.json> [--allow-missing]

退出码: 0 全部一致 / 1 有不一致 / 2 无法解析
未验证：本脚本尚未在有真实 .ko 的环境下跑过完整流程（手机端只验证过基准表提取部分）。
"""
import json
import re
import struct
import subprocess
import sys


def read_versions(path):
    """解析 ELF64 的 __versions 段，返回 {symbol: crc}"""
    data = open(path, "rb").read()
    if data[:4] != b"\x7fELF" or data[4] != 2:
        raise SystemExit("不是 ELF64 文件")
    # ELF64 header
    e_shoff = struct.unpack_from("<Q", data, 0x28)[0]
    e_shentsize = struct.unpack_from("<H", data, 0x3A)[0]
    e_shnum = struct.unpack_from("<H", data, 0x3C)[0]
    e_shstrndx = struct.unpack_from("<H", data, 0x3E)[0]

    def sh(i):
        o = e_shoff + i * e_shentsize
        name, typ = struct.unpack_from("<II", data, o)
        flags, addr, off, size = struct.unpack_from("<QQQQ", data, o + 8)
        return name, off, size

    _, stroff, strsize = sh(e_shstrndx)
    strtab = data[stroff:stroff + strsize]

    for i in range(e_shnum):
        name_off, off, size = sh(i)
        name = strtab[name_off:strtab.find(b"\0", name_off)].decode("latin1")
        if name == "__versions":
            rec = 8 + 56  # unsigned long crc + char name[56]
            tbl = {}
            for k in range(size // rec):
                crc, = struct.unpack_from("<Q", data, off + k * rec)
                nm = data[off + k * rec + 8: off + (k + 1) * rec].split(b"\0")[0].decode("latin1")
                if nm:
                    tbl[nm] = crc & 0xFFFFFFFF
            return tbl
    raise SystemExit("找不到 __versions 段（模块是否 CONFIG_MODVERSIONS 编译？）")


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    ko, base = sys.argv[1], sys.argv[2]
    got = read_versions(ko)
    want = json.load(open(base))

    missing = [k for k in got if k not in want]
    bad = [(k, got[k], want[k]) for k in got if k in want and got[k] != want[k]]

    print(f"模块: {ko}")
    print(f"模块导入符号: {len(got)}  基准表: {len(want)}")
    print(f"一致: {len(got) - len(bad) - len(missing)}")
    print(f"CRC 不一致: {len(bad)}")
    print(f"基准表里没有的符号: {len(missing)}")

    if bad:
        print("\n--- 不一致（模块值 / 手机值） ---")
        for k, a, b in bad[:40]:
            print(f"  {k:45s} 0x{a:08x} != 0x{b:08x}")
    if missing:
        print("\n--- 基准表缺失（可能是新内核才有的符号） ---")
        for k in missing[:20]:
            print(f"  {k}")

    if bad or (missing and "--allow-missing" not in sys.argv):
        print("\n结论: FAIL —— 请勿上机加载")
        return 1
    print("\n结论: PASS —— CRC 与手机内核一致，可进入 rmmod/insmod 往返验证")
    return 0


if __name__ == "__main__":
    sys.exit(main())
