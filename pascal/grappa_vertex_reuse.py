"""Build GRAPPA 3 depth-only variants from locally validated Geometry 2 shaders."""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile


def reuse(ir):
    # Limit the transformation to the two-phase Corner ABI, with B reading
    # only instance-uniform inputs from A and the selected local vertex ID.
    if '!"vs", i32 6, i32 6' not in ir or 'emu.sel:' not in ir:
        return None
    if any(x in ir for x in ('@dx.op.wave', 'atomic', 'volatile', 'RWByte', 'RWBuffer', 'RWTexture', 'RWStructured')):
        return None
    if not re.search(r'^; SV_Position\s+0\s+xyzw\s+0\s+POS\s+float\s+xyzw', ir, re.M):
        return None
    head, edge, rest = ir.partition('\n  br label %b.0\n')
    body, close, tail = rest.partition('\n}')
    if not edge or not close or '%emu.t = select ' not in head:
        return None
    if body.count('storeOutput') != 4 or body.count('ret void') != 1:
        return None
    if re.search(r'^\s*store |^  call void (?!@dx.op.storeOutput)', body, re.M):
        return None
    if any(not re.fullmatch(r'%(?:[ab]\.\d+|dx\.types\.[\w.]+|emu\.(?:sel|t|gx))', ref)
           for ref in re.findall(r'%[\w.]+', body)):
        return None
    if set(re.findall(r'@dx\.op\.(\w+)', body)) - {
            'binary', 'unary', 'tertiary', 'unaryBits', 'legacyF16ToF32', 'isSpecialFloat',
            'storeOutput', 'cbufferLoadLegacy', 'bufferLoad', 'rawBufferLoad', 'sampleLevel',
            'annotateHandle', 'createHandleFromHeap', 'createHandleFromBinding'}:
        return None
    # Reject primitive-dependent inputs from A. Different primitives may
    # share the result only when B depends on the same instance and vertex.
    defs = dict(re.findall(r'^  (%a\.\d+) = (.*)$', head, re.M))
    todo = set(re.findall(r'%a\.\d+', body))
    seen = set()
    while todo:
        key = todo.pop()
        if key in seen or key == '%emu.gx':
            continue
        seen.add(key)
        rhs = defs.get(key, '')
        if not rhs or 'phi ' in rhs or 'undef' in rhs:
            return None
        todo.update(ref for ref in re.findall(r'%[\w.]+', rhs) if not ref.startswith('%dx.types.'))
    outputs = re.findall(r'^  call void @dx.op.storeOutput.f32\(i32 5, i32 0, i32 0, i8 (\d), float (%b\.\d+)\).*$', body, re.M)
    if [x for x, _ in outputs] != list('0123'):
        return None
    end = re.search(r'\n(b\.\d+):[^\n]*\n  ret void\s*$', body)
    block = re.search(r'\n(b\.\d+):[^\n]*\n(?:  call void @dx.op.storeOutput.f32[^\n]*\n){4}  br label %(b\.\d+)\n', body)
    if not end or not block or block[2] != end[1]:
        return None
    if not all(x in ir for x in ('attributes #0 = { nounwind readnone }',
                                  'attributes #1 = { nounwind readonly }', 'attributes #2 = { nounwind }')):
        return None
    # On Pascal waves are 32 wide. Higher lanes on wider devices run
    # independently. Use both full IDs, without packing or hashing them.
    election = """
  %vr.v = call %dx.types.fouri32 @dx.op.waveMatch.i32(i32 165, i32 %emu.t)
  %vr.g = call %dx.types.fouri32 @dx.op.waveMatch.i32(i32 165, i32 %emu.gx)
  %vr.vm = extractvalue %dx.types.fouri32 %vr.v, 0
  %vr.gm = extractvalue %dx.types.fouri32 %vr.g, 0
  %vr.mask = and i32 %vr.vm, %vr.gm
  %vr.first = call i32 @dx.op.unaryBits.i32(i32 32, i32 %vr.mask)
  %vr.lane = call i32 @dx.op.waveGetLaneIndex(i32 111)
  %vr.low = icmp ult i32 %vr.lane, 32
  %vr.src = select i1 %vr.low, i32 %vr.first, i32 %vr.lane
  %vr.leader = icmp eq i32 %vr.lane, %vr.src
  br i1 %vr.leader, label %b.0, label %vr.join
"""
    # Reconverge before reading from a peer. Carry the no-output route too.
    body = body[:block.start()] + '\n' + block[1] + ':\n  br label %vr.join\n' + body[block.end():]
    body = body.rstrip().removesuffix('ret void') + 'br label %vr.join\n'
    edges = f'[ 0, %emu.sel ], [ 0, %{end[1]} ], [ 1, %{block[1]} ]'
    join = ['vr.join:', '  %vr.valid = phi i32 ' + edges]
    for i, val in outputs:
        join.append(f'  %vr.o{i} = phi float [ 0.0, %emu.sel ], [ 0.0, %{end[1]} ], [ {val}, %{block[1]} ]')
    join += ['  %vr.has = call i32 @dx.op.waveReadLaneAt.i32(i32 117, i32 %vr.valid, i32 %vr.src)',
             '  %vr.write = icmp ne i32 %vr.has, 0']
    for i, _ in outputs:
        join.append(f'  %vr.r{i} = call float @dx.op.waveReadLaneAt.f32(i32 117, float %vr.o{i}, i32 %vr.src)')
    join += ['  br i1 %vr.write, label %vr.emit, label %vr.done', 'vr.emit:']
    for i, _ in outputs:
        join.append(f'  call void @dx.op.storeOutput.f32(i32 5, i32 0, i32 0, i8 {i}, float %vr.r{i})')
    join += ['  br label %vr.done', 'vr.done:', '  ret void']
    decl = """
declare %dx.types.fouri32 @dx.op.waveMatch.i32(i32, i32) #2
declare i32 @dx.op.waveGetLaneIndex(i32) #1
declare float @dx.op.waveReadLaneAt.f32(i32, float, i32) #2
declare i32 @dx.op.waveReadLaneAt.i32(i32, i32, i32) #2
"""
    if 'declare i32 @dx.op.unaryBits.i32' not in ir:
        decl += 'declare i32 @dx.op.unaryBits.i32(i32, i32) #0\n'
    head = head.replace('define void @main()', '%dx.types.fouri32 = type { i32, i32, i32, i32 }\ndefine void @main()')
    tail, changes = re.subn(r'(!\d+ = !\{i32 0, i64 )(\d+)\}',lambda m:m[1]+str(int(m[2]) | 0x80000)+'}',tail)
    if changes != 1:
        return None
    return head + election + body + '\n'.join(join) + '\n}\n' + decl + tail


def build(root, out):
    conv = root/'meshemu/tools/meshemu-conv.exe'
    out.mkdir(exist_ok=True, parents=True)
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        ll, dx = Path(tmp)/'corner.ll', Path(tmp)/'output.dxil'
        for src in (root/'meshemu/geometry2').glob('*.dxil'):
            subprocess.run([conv,'disasm',src,ll],check=True)
            original = ll.read_text()
            patched = reuse(original)
            if not patched:
                continue
            ll.write_text(patched)
            subprocess.run([conv,'asm',ll,dx],check=True)
            subprocess.run([conv,'disasm',dx,ll],check=True)
            result = ll.read_text()
            if (result.count('call void @dx.op.storeOutput') != original.count('call void @dx.op.storeOutput')
                    or result.count('call %dx.types.fouri32 @dx.op.waveMatch') != 2
                    or result.count('call float @dx.op.waveReadLaneAt') != 4
                    or result.count('call i32 @dx.op.waveReadLaneAt') != 1):
                raise ValueError(src)
            (out/src.name).write_bytes(dx.read_bytes())
            print(src.name)
            total += 1
    if not total:
        raise ValueError('No matching Geometry 2 position shaders')
    print(total, 'validated')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('out',type=Path)
    build(**vars(parser.parse_args()))
