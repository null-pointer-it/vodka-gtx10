"""Share repeated integer expressions in three exact Geometry 2 compute shaders."""
import argparse
import bisect
from pathlib import Path
import re
import subprocess
import tempfile


def addresses(base):
    return [f"add i32 %{base}, {n}" for n in (1240, 1244, 1248)]


PLAN = {
    "c09438e2349a74de155a45f2edcca1d1": ["lshr i32 %25, 28", *addresses(82)],
    "200653091362c667512e064754f5f953": ["lshr i32 %27, 28", *addresses(283)],
    "9ede5171ad7a4a7259c571441542e9f7": [
        "lshr i32 %48, 5", "and i32 %25, 3", "lshr i32 %25, 24", "and i32 %19, 134217727"
    ],
}
REF = re.compile(r"(%|<label>:)(\d+)\b")
DEF = re.compile(r"^  %(\d+) = (.*)$", re.M)


def transform(ir, key):
    # Insert immediately after the source definition, which already dominates
    # every use. Only total, side-effect-free operations with constant RHS.
    defs = {int(n): rhs for n, rhs in DEF.findall(ir)}
    insert, aliases = {}, {}
    for i, expr in enumerate(PLAN[key]):
        op, base, imm = re.fullmatch(r"(and|add|lshr) i32 %(\d+), (\d+)", expr).groups()
        if op == "lshr" and int(imm) >= 32:
            raise ValueError(expr)
        if not defs[int(base)].startswith(("extractvalue %dx.types.CBufRet.i32 ", "mul i32 ")):
            raise ValueError(base)
        indices = [n for n, rhs in defs.items() if rhs == expr]
        if len(indices) < 20 or min(indices) <= int(base):
            raise ValueError(expr)
        name = f"%grappa.i{i}"
        insert.setdefault(int(base), []).append(f"  {name} = {expr}")
        aliases.update(dict.fromkeys(indices, name))
    removed = sorted(aliases)

    def replace(m):
        n = int(m[2])
        return aliases.get(n, m[1] + str(n - bisect.bisect_left(removed, n)))

    lines = []
    for line in ir.splitlines():
        match = DEF.match(line)
        n = int(match[1]) if match else None
        if n not in aliases:
            lines.append(line)
            lines.extend(insert.get(n, []))
    return REF.sub(replace, "\n".join(lines)) + "\n", len(aliases) - len(PLAN[key])


def canonical(ir):
    # Independently expand the integer expressions at every use. Compare
    # everything else in order, including branches, barriers and FP flags.
    main = ir.split("define void @main() {", 1)[1].split("\n}", 1)[0]
    ids, values, lines = {"%0": "v0"}, {}, []
    for line in main.splitlines():
        label = re.match(r"; <label>:(\d+)", line)
        if label:
            line = "block %" + label[1]
        line = line.partition(";")[0].strip()
        if not line:
            continue
        lhs = re.match(r"(?:block )?(%[\w.]+)(?: = (.*))?$", line)
        if lhs and re.fullmatch(r"(?:and|add|lshr) i32 %(?:\d+|grappa\.i\d+), \d+", lhs[2] or ""):
            values[lhs[1]] = lhs[2]
            continue
        if lhs:
            ids[lhs[1]] = f"v{len(ids)}"
        lines.append(line)

    def expand(m):
        token = m[0]
        if token in values:
            return "(" + re.sub(r"%(?:\d+|grappa\.i\d+)\b", expand, values[token]) + ")"
        return ids[token]
    return re.sub(r"%(?:\d+|grappa\.i\d+)\b", expand, "\n".join(lines))


def build(inputs, converter, out):
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        ll, dx = Path(tmp) / "shader.ll", Path(tmp) / "shader.dxil"
        for src in inputs:
            raw = src.read_bytes()
            key = raw[4:20].hex()
            if raw[:4] != b"DXBC" or key not in PLAN:
                raise ValueError(src)
            subprocess.run([converter, "disasm", src, ll], check=True)
            original = ll.read_text()
            patched, saved = transform(original, key)
            ll.write_text(patched)
            subprocess.run([converter, "asm", ll, dx], check=True)
            subprocess.run([converter, "disasm", dx, ll], check=True)
            result = ll.read_text()
            if canonical(original) != canonical(result):
                raise ValueError(f"Instruction mismatch in {key}")
            blob = dx.read_bytes()
            if blob[:4] != b"DXBC" or blob[4:20] in (bytes(16), raw[4:20]):
                raise ValueError("Invalid output digest")
            print(key, blob[4:20].hex(), saved, "fewer instructions")
            (out / (key + ".dxil")).write_bytes(blob)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("converter", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("inputs", nargs="+", type=Path)
    build(**vars(parser.parse_args()))
