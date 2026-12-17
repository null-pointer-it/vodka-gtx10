"""Specialize local Corner vertex shaders selected from a MeshEmu profile."""
import argparse
import collections
from pathlib import Path
import re
import subprocess
import tempfile

REF = re.compile(r'%[\w.$-]+')
ASSIGN = re.compile(r'^  (%[\w.$-]+) = (.*)')
LABEL = re.compile(r'^([\w.$-]+):')
PURE = set('add sub mul udiv sdiv urem srem shl lshr ashr and or xor fadd fsub fmul fdiv frem fneg '
           'trunc zext sext fptrunc fpext fptoui fptosi uitofp sitofp bitcast icmp fcmp select phi '
           'extractvalue insertvalue extractelement insertelement shufflevector'.split())
READ = set('unary unaryBits binary tertiary quaternary dot2 dot3 dot4 legacyF16ToF32 legacyF32ToF16 '
           'annotateHandle createHandle createHandleFromBinding createHandleFromHeap cbufferLoadLegacy '
           'rawBufferLoad bufferLoad textureLoad sampleLevel isSpecialFloat loadInput'.split())


def pure(rhs):
    if rhs.split()[0] in PURE:
        return True
    call = re.match(r'call .*?@dx\.op\.(\w+)', rhs)
    return bool(call and call[1] in READ)


def share_entry(lines):
    """Reuse identical entry calculations that dominate both copies."""
    known, alias = {}, {}
    block = ''
    result = []
    for line in lines:
        if label := LABEL.match(line):
            block = label[1]
        if alias and '%b.' in line:
            line = REF.sub(lambda m: alias.get(m[0], m[0]), line)
        m = ASSIGN.match(line)
        if m and block in ('a.0', 'b.0'):
            rhs = m[2].partition(';')[0].strip()
            # Only arithmetic, immutable constants and handles. Never share
            # texture or raw-buffer contents across branches or UAV accesses.
            op = rhs.split()[0]
            safe = op in PURE - {'phi'} or re.search(
                r'@dx\.op\.(?:cbufferLoadLegacy|createHandleFromBinding|annotateHandle|binary|tertiary)\b', rhs)
            if safe and 'undef' not in rhs and 'poison' not in rhs:
                if block == 'a.0':
                    known[rhs] = m[1]
                elif rhs in known:
                    alias[m[1]] = known[rhs]
                    continue
        result.append(line)
    return result


def early_cull(lines):
    """Jump to Corner's own clip output once the final triangle count is known."""
    mid = next(i for i, l in enumerate(lines) if l.startswith('emu.mid:'))
    stores = [(i, m[1]) for i, l in enumerate(lines[:mid])
              if (m := re.match(r'  store i32 ([%\w.-]+), i32\* %emu.pnp,', l))]
    if len(stores) != 2 or stores[0][1] != '0':
        return lines
    i, count = stores[1]
    if not count.startswith('%a.') or 'emu.cull:' not in '\n'.join(lines):
        return lines
    # Require an acyclic primitive phase with no visible side effects.
    seen = set()
    for l in lines[:mid]:
        if label := LABEL.match(l):
            seen.add(label[1])
        if any(t in seen for t in re.findall(r'label %([\w.]+)', l)):
            return lines
        if l.startswith('  store ') and 'i32* %emu.' not in l:
            return lines
        if any(x in l for x in ('atomic', 'volatile', 'call void', 'switch ')):
            return lines
    old = next(LABEL.match(l)[1] for l in reversed(lines[:i]) if LABEL.match(l))
    if not old.startswith('a.') or any(' = phi ' in l and ('%'+old+' ]') in l for l in lines):
        return lines
    return lines[:i+1] + [
        f'  %grappa.live = icmp ult i32 %emu.p, {count}',
        '  br i1 %grappa.live, label %grappa.indices, label %emu.cull',
        'grappa.indices:',
    ] + lines[i+1:]


def specialize(text, v2=False):
    """Slice the two copies separately. Preserve control dependencies and all stores."""
    start = text.index('define void ')
    end = text.index('\n}', start)
    lines = text[start:end].splitlines()
    if not any(x.startswith('emu.mid:') for x in lines):
        raise ValueError('not Corner')
    # The emitter compares the primitive thread to itself. For those sites
    # only, a conditional write of three indices is just three stores.
    same = {m[1] for l in lines if (m := re.match(r'  (%a\.\w+) = add i32 %emu.p, 0$', l))}
    always = {m[1] for l in lines if (m := re.match(r'  (%emu\.e\d+\.c) = icmp eq i32 (%a\.\w+), %emu.p$', l)) and m[2] in same}
    alias = {}
    keep = []
    for line in lines:
        m = re.match(r'  (%emu\.e\d+\.n\d) = select i1 (%emu\.e\d+\.c), i32 ([%\w.-]+), i32 %emu\.e\d+\.o\d$', line)
        if m and m[2] in always:
            alias[m[1]] = m[3]
            continue
        keep.append(REF.sub(lambda r: alias.get(r[0], r[0]), line) if '%emu.e' in line else line)
    lines = keep
    # Remove dead SSA chains, including unused phi cycles. Keep unknown
    # instructions, all memory effects and every branch as roots.
    def prune(lines):
        deps, work = {}, []
        for l in lines:
            code = l.partition(';')[0]
            m = ASSIGN.match(code)
            if m and (pure(m[2]) or m[2].startswith('load i32, i32* %emu.pi')):
                deps[m[1]] = REF.findall(m[2])
            else:
                work.extend(REF.findall(code))
        while work:
            work.extend(deps.pop(work.pop(), ()))
        return [l for l in lines if not ((m := ASSIGN.match(l)) and m[1] in deps)]

    lines = prune(lines)
    # A branch whose arms contain only unconditional jumps to the same
    # phi-free join cannot affect outputs. Never bypass a loop or a store.
    for _ in range(12):
        blocks = {'entry': []}
        for line in lines:
            if m := LABEL.match(line):
                blocks[m[1]] = []
            if line.strip():
                blocks[next(reversed(blocks))].append(line)
        jump = {}
        for name, body in blocks.items():
            if len(body) == 2 and (m := re.fullmatch(r'  br label %([\w.]+)', body[-1])):
                jump[name] = m[1]
        def join(name):
            seen = set()
            while name in jump and name not in seen:
                seen.add(name)
                name = jump[name]
            return name
        changed = False
        for name, body in blocks.items():
            m = re.fullmatch(r'  br i1 [^,]+, label %([\w.]+), label %([\w.]+)', body[-1])
            if not m:
                continue
            dest = join(m[1])
            if dest != join(m[2]) or dest in jump or any(' = phi ' in l for l in blocks[dest]):
                continue
            body[-1] = '  br label %' + dest
            changed = True
        if not changed:
            break
        # Drop only now-unreferenced trampoline blocks.
        while True:
            used = {r for b in blocks.values() for r in re.findall(r'label %([\w.]+)', b[-1])}
            dead = (set(blocks) & set(jump)) - used
            if not dead:
                break
            for key in dead:
                del blocks[key]
        lines = prune([l for b in blocks.values() for l in b])
    if v2:
        lines = early_cull(share_entry(lines))
    return text[:start] + '\n'.join(lines) + text[end:]


def build(root, log, out, v2=False):
    weights = collections.Counter()
    for line in log.read_text(errors='replace').splitlines():
        m = re.search(r' ([\d.]+) ms/s .*us/call  mesh ([0-9a-f]{16})(?: ([0-9a-f]{16}))?', line)
        if m:
            weights[m[2], m[3] or 'none'] += float(m[1])
    tool = root / 'meshemu/tools/meshemu-conv.exe'
    out.mkdir(parents=True, exist_ok=True)
    files = list((root / 'meshemu/cache').glob('*.cv11.dxil'))
    total = collections.Counter()
    with tempfile.TemporaryDirectory() as tmp:
        ll, dx = Path(tmp)/'corner.ll', Path(tmp)/'corner.dxil'
        for (ms, ps), weight in weights.most_common():
            matches = [f for f in files if f.name.startswith(ms) and '_'+ps in f.name]
            if len(matches) != 1:
                continue
            src = matches[0]
            subprocess.run([tool, 'disasm', src, ll], check=True)
            before = ll.read_text()
            after = specialize(before, v2)
            total['early exits'] += int('%grappa.live =' in after)
            if before == after:
                continue
            ll.write_text(after)
            subprocess.run([tool, 'asm', ll, dx], check=True)
            subprocess.run([tool, 'disasm', dx, ll], check=True)
            final = ll.read_text()
            stores = lambda s: [l.strip() for l in s.splitlines() if 'call void @dx.op.storeOutput' in l]
            if stores(before) != stores(final):
                raise ValueError('Output layout changed: '+src.name)
            for tag, data in [('before', before), ('after', final)]:
                total[tag] += sum(bool(ASSIGN.match(l)) for l in data.splitlines())
                total[tag+' branches'] += data.count('br i1 ')
                total[tag+' reads'] += len(re.findall(r'call .*@dx.op.(rawBufferLoad|bufferLoad|textureLoad|cbufferLoadLegacy)',data))
            digest = src.read_bytes()[4:20].hex()
            (out / (digest+'.dxil')).write_bytes(dx.read_bytes())
            total['validated'] += 1
        print(len(weights), dict(total))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--v2', action='store_true')
    for name in ('root','log','out'):
        ap.add_argument(name, type=Path)
    build(**vars(ap.parse_args()))
