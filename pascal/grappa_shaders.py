"""Build two local Pascal variants from exact VODKA cache entries. Never edit the cache."""
import argparse
import bisect
import re
import subprocess
import tempfile
from pathlib import Path

SMALL = "11b4a5daa3929fa6cdf7087b4d2bfeb7"
LARGE = "c09438e2349a74de155a45f2edcca1d1"


def specialize(text, key):
    def edit(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(f"Unexpected IR: {old}")
        text = text.replace(old, new)

    if key == SMALL:
        # In block 34, %9 < ubfe(width=15), %35 <= 65535.
        # %43 <= 2*(32766+65535), %48 >= 2147483584-12.
        # The unsigned minimum therefore always selects %43.
        edit("%39 = icmp eq i32 %37, 0", "%39 = icmp sge i32 %11, 0")
        edit("%50 = add i32 %49, %47", "%50 = add i32 %43, %47")
        removed = [37, 48, 49]
    elif key == LARGE:
        # Only LDS[160] is used by wave allocation. The next store targets
        # LDS[0], with another group barrier before any cross-wave consumer.
        barrier = "  call void @dx.op.barrier(i32 80, i32 9)"
        lines = text.splitlines(True)
        barriers = [i for i, line in enumerate(lines) if line.startswith(barrier)]
        if len(barriers) != 6 or "%19 = add i32 %18, %15" not in lines[barriers[1]-1]:
            raise ValueError("Unexpected synchronization layout")
        del lines[barriers[1]]
        text = "".join(lines)
        # Reuse the lane index and masked lane computed in the same basic block.
        edit("%65 = lshr i32 %64, 6", "%65 = lshr i32 %14, 6")
        edit("%15209 = lshr i32 %68, 5", "%15209 = lshr i32 %15, 5")
        edit("%15315 = icmp eq i32 %15314, %68", "%15315 = icmp eq i32 %15314, %15")
        removed = [9, 63, 64, 68]
        edit("%10 = icmp eq i32 %9, 0", "%10 = icmp eq i32 %7, 0")
    else:
        raise ValueError(key)
    for n in removed:
        text, count = re.subn(rf"^  %{n} = .*\n", "", text, flags=re.M)
        if count != 1:
            raise ValueError(n)

    def renumber(m):
        n = int(m[2])
        if n in removed:
            raise ValueError(f"Live reference to {n}")
        return m[1] + str(n - bisect.bisect_left(removed, n))

    return re.sub(r"(%|<label>:)(\d+)\b", renumber, text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("converter", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        src, ll, dst = (Path(tmp) / s for s in ("in.dxil", "shader.ll", "out.dxil"))
        for key, name in [(SMALL, "8a/e898f809bf38017a875ab9ed07b178118d7669601b719759f3da5243253ee3"),
                          (LARGE, "f7/aadeea42020368b0c5498630ac0021a144dfd29f4b797e34b6f35a12644d1a")]:
            raw = (args.cache / name).read_bytes()
            blob = raw[12:12+int.from_bytes(raw[8:12], "little")]
            if blob[:20] != b"DXBC" + bytes.fromhex(key):
                raise ValueError("Unexpected input shader")
            src.write_bytes(blob)
            subprocess.run([args.converter, "disasm", src, ll], check=True)
            ll.write_text(specialize(ll.read_text(), key))
            subprocess.run([args.converter, "asm", ll, dst], check=True)
            subprocess.run([args.converter, "disasm", dst, ll], check=True)
            result = dst.read_bytes()
            if result[:4] != b"DXBC" or result[4:20] in (bytes(16), blob[4:20]):
                raise ValueError("Invalid output digest")
            print(key, len(blob), "->", len(result), result[4:20].hex())
            (args.out / (key + ".dxil")).write_bytes(result)
