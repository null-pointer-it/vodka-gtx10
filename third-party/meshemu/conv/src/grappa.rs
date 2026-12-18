//! Corner specialization for the profiled Geometry 2 shaders. Keep the original
//! cv11 container intact so the proxy can retry it if PSO creation fails.
use super::{assemble, disassemble, err, ir, pak, Dxc};
use regex::Regex;
use std::{
    collections::{HashMap, HashSet},
    fs,
    path::Path,
};

const VARIANTS: &str = include_str!("grappa-variants.txt");

fn expected(id: &str) -> Option<&'static str> {
    VARIANTS.lines().find_map(|line| {
        let mut cols = line.split_whitespace();
        (cols.next()? == "geometry2" && cols.next()? == id)
            .then(|| cols.next())
            .flatten()
    })
}

fn substitute(line: &str, refs: &Regex, aliases: &HashMap<String, String>) -> String {
    refs.replace_all(line, |m: &regex::Captures| {
        aliases
            .get(&m[0])
            .cloned()
            .unwrap_or_else(|| m[0].to_owned())
    })
    .into_owned()
}

fn prune(lines: &mut Vec<String>, refs: &Regex, pure: &Regex, reads: &Regex) {
    let mut deps = HashMap::new();
    let mut live = Vec::new();
    for line in lines.iter() {
        let code = line.split(';').next().unwrap();
        if let Some((id, rhs)) = code.trim_start().split_once(" = ") {
            if id.starts_with('%')
                && (pure.is_match(rhs)
                    || reads.is_match(rhs)
                    || rhs.starts_with("load i32, i32* %emu.pi"))
            {
                deps.insert(
                    id,
                    refs.find_iter(rhs).map(|m| m.as_str()).collect::<Vec<_>>(),
                );
                continue;
            }
        }
        live.extend(refs.find_iter(code).map(|m| m.as_str()));
    }
    while let Some(id) = live.pop() {
        if let Some(inputs) = deps.remove(id) {
            live.extend(inputs)
        }
    }
    let dead: HashSet<String> = deps.keys().map(|s| s.to_string()).collect();
    lines.retain(|l| {
        !l.trim_start()
            .split_once(" = ")
            .is_some_and(|(id, _)| dead.contains(id))
    });
}

fn optimize(text: &str) -> Option<String> {
    let start = text.find("define void ")?;
    let end = start + text[start..].find("\n}")?;
    let body = &text[start..end];
    if !body.contains("\nemu.mid:") {
        return None;
    }
    let re = |s| Regex::new(s).unwrap();
    let refs = re(r"%[\w.$-]+");
    let label = re(r"^([\w.$-]+):");
    let pure = re(
        r"^(add|sub|mul|udiv|sdiv|urem|srem|shl|lshr|ashr|and|or|xor|fadd|fsub|fmul|fdiv|frem|fneg|trunc|zext|sext|fptrunc|fpext|fptoui|fptosi|uitofp|sitofp|bitcast|icmp|fcmp|select|phi|extractvalue|insertvalue|extractelement|insertelement|shufflevector)\b",
    );
    let reads = re(
        r"^call .*?@dx\.op\.(unary|unaryBits|binary|tertiary|quaternary|dot2|dot3|dot4|legacyF16ToF32|legacyF32ToF16|annotateHandle|createHandle|createHandleFromBinding|createHandleFromHeap|cbufferLoadLegacy|rawBufferLoad|bufferLoad|textureLoad|sampleLevel|isSpecialFloat|loadInput)\b",
    );
    let same = re(r"(?m)^  (%a\.\w+) = add i32 %emu.p, 0$");
    let cmp = re(r"(?m)^  (%emu\.e\d+\.c) = icmp eq i32 (%a\.\w+), %emu.p$");
    let select = re(
        r"^  (%emu\.e\d+\.n\d) = select i1 (%emu\.e\d+\.c), i32 ([%\w.-]+), i32 %emu\.e\d+\.o\d$",
    );
    let ids: HashSet<_> = same.captures_iter(body).map(|m| m[1].to_owned()).collect();
    let always: HashSet<_> = cmp
        .captures_iter(body)
        .filter(|m| ids.contains(&m[2]))
        .map(|m| m[1].to_owned())
        .collect();
    let mut aliases = HashMap::new();
    let mut lines = Vec::new();
    for line in body.lines() {
        if let Some(m) = select.captures(line) {
            if always.contains(&m[2]) {
                aliases.insert(m[1].to_owned(), m[3].to_owned());
                continue;
            }
        }
        lines.push(substitute(line, &refs, &aliases));
    }
    prune(&mut lines, &refs, &pure, &reads);
    let branch = re(r"^  br i1 [^,]+, label %([\w.]+), label %([\w.]+)$");
    let jump = re(r"^  br label %([\w.]+)$");
    let target = re(r"label %([\w.]+)");
    for _ in 0..12 {
        let mut blocks = vec![("entry".to_owned(), Vec::new())];
        for line in &lines {
            if let Some(m) = label.captures(line) {
                blocks.push((m[1].to_owned(), Vec::new()))
            }
            if !line.trim().is_empty() {
                blocks.last_mut()?.1.push(line.clone())
            }
        }
        let mut jumps = HashMap::new();
        let mut joins = HashSet::new();
        for (name, b) in &blocks {
            if b.len() == 2 {
                if let Some(m) = jump.captures(&b[1]) {
                    jumps.insert(name.clone(), m[1].to_owned());
                }
            }
            if !b.iter().any(|l| l.contains(" = phi ")) {
                joins.insert(name.clone());
            }
        }
        let follow = |s: &str| {
            let mut x = s.to_owned();
            for _ in 0..jumps.len() {
                if let Some(next) = jumps.get(&x) {
                    x = next.clone()
                } else {
                    break;
                }
            }
            x
        };
        let mut changed = false;
        for (_, b) in &mut blocks {
            let last = b.last_mut()?;
            if let Some(m) = branch.captures(last) {
                let dest = follow(&m[1]);
                if dest == follow(&m[2]) && !jumps.contains_key(&dest) && joins.contains(&dest) {
                    *last = format!("  br label %{dest}");
                    changed = true;
                }
            }
        }
        if !changed {
            break;
        }
        loop {
            let used: HashSet<_> = blocks
                .iter()
                .flat_map(|(_, b)| {
                    target
                        .captures_iter(b.last().unwrap())
                        .map(|m| m[1].to_owned())
                })
                .collect();
            let n = blocks.len();
            blocks.retain(|(name, _)| !jumps.contains_key(name) || used.contains(name));
            if n == blocks.len() {
                break;
            }
        }
        lines = blocks.into_iter().flat_map(|(_, b)| b).collect();
        prune(&mut lines, &refs, &pure, &reads);
    }
    // Share only entry computations dominated by a.0.
    let safe = re(
        r"@dx\.op\.(cbufferLoadLegacy|createHandleFromBinding|annotateHandle|binary|tertiary)\b",
    );
    let mut block = String::new();
    let mut known = HashMap::new();
    aliases.clear();
    lines.retain_mut(|line| {
        if let Some(m) = label.captures(line) {
            block = m[1].to_owned()
        }
        if line.contains("%b.") {
            *line = substitute(line, &refs, &aliases)
        }
        if let Some((id, rhs)) = line.trim_start().split_once(" = ") {
            let rhs = rhs.split(';').next().unwrap().trim();
            if ((pure.is_match(rhs) && !rhs.starts_with("phi ")) || safe.is_match(rhs))
                && !rhs.contains("undef")
                && !rhs.contains("poison")
            {
                if block == "a.0" {
                    known.insert(rhs.to_owned(), id.to_owned());
                }
                if block == "b.0" {
                    if let Some(prev) = known.get(rhs) {
                        aliases.insert(id.to_owned(), prev.clone());
                        return false;
                    }
                }
            }
        }
        true
    });
    if let Some((i, n)) = early_cull(&lines) {
        lines.insert(i+1,format!("  %grappa.live = icmp ult i32 %emu.p, {n}\n  br i1 %grappa.live, label %grappa.indices, label %emu.cull\ngrappa.indices:"));
    }
    Some(format!(
        "{}{}{}",
        &text[..start],
        lines.join("\n"),
        &text[end..]
    ))
}

pub fn generate(dxc: &Dxc, vs: &[u8], dir: &Path) -> ir::R<bool> {
    if vs.len() < 20 || !vs.starts_with(b"DXBC") {
        return Ok(false);
    }
    let id = pak::shader_id(vs);
    let Some(want) = expected(&id) else {
        return Ok(false);
    };
    let path = dir.join(format!("{id}.dxil"));
    let matches = |b: &[u8]| b.len() >= 20 && b.starts_with(b"DXBC") && pak::shader_id(b) == want;
    if fs::read(&path).is_ok_and(|b| matches(&b)) {
        return Ok(true);
    }
    let before = disassemble(dxc, vs)?;
    let ir = optimize(&before).ok_or_else(|| err("unexpected Corner layout"))?;
    let blob = assemble(dxc, &ir)?;
    if !matches(&blob) {
        return Err(err(format!("unexpected Geometry 2 output for {id}")));
    }
    fs::create_dir_all(dir).map_err(err)?;
    let tmp = path.with_extension(format!(
        "{}.{}.tmp",
        std::process::id(),
        format_args!("{:?}", std::thread::current().id())
    ));
    fs::write(&tmp, blob).map_err(err)?;
    fs::rename(tmp, path).map_err(err)?;
    Ok(true)
}

// Only split the primitive phase at a unique final count write. A back edge,
// effect or phi using the former predecessor would make the shortcut unsafe.
fn early_cull(lines: &[String]) -> Option<(usize, String)> {
    let count = Regex::new(r"^  store i32 ([%\w.-]+), i32\* %emu.pnp,").unwrap();
    let label = Regex::new(r"^([\w.$-]+):").unwrap();
    let dest = Regex::new(r"label %([\w.]+)").unwrap();
    if !lines.iter().any(|l| l.starts_with("emu.cull:")) {
        return None;
    }
    let mut seen = HashSet::new();
    let mut block = String::new();
    let mut stores = Vec::new();
    for (i, l) in lines
        .iter()
        .enumerate()
        .take_while(|(_, l)| !l.starts_with("emu.mid:"))
    {
        if let Some(m) = label.captures(l) {
            block = m[1].to_owned();
            seen.insert(block.clone());
        }
        if dest.captures_iter(l).any(|m| seen.contains(&m[1]))
            || (l.starts_with("  store ") && !l.contains("i32* %emu."))
            || ["atomic", "volatile", "call void", "switch "]
                .iter()
                .any(|x| l.contains(x))
        {
            return None;
        }
        if let Some(m) = count.captures(l) {
            stores.push((i, m[1].to_owned(), block.clone()))
        }
    }
    if stores.len() != 2 || stores[0].1 != "0" {
        return None;
    }
    let (i, n, old) = stores.pop()?;
    let pred = format!("%{old} ]");
    if !n.starts_with("%a.")
        || !old.starts_with("a.")
        || lines
            .iter()
            .any(|l| l.contains(" = phi ") && l.contains(&pred))
    {
        return None;
    }
    Some((i, n))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_profiled_corner_ids_are_selected() {
        let ids: HashSet<_> = VARIANTS
            .lines()
            .filter_map(|line| line.strip_prefix("geometry2 "))
            .map(|line| line.split_whitespace().next().unwrap())
            .collect();
        assert_eq!(ids.len(), 53);
        for id in ids {
            assert_eq!(expected(id).unwrap().len(), 32);
        }
        assert_eq!(expected("11b4a5daa3929fa6cdf7087b4d2bfeb7"), None);
    }

    #[test]
    fn culling_respects_side_effects_and_predecessors() {
        let mut lines: Vec<String> = [
            "a.0:",
            "  store i32 0, i32* %emu.pnp, align 4",
            "  store i32 %a.n, i32* %emu.pnp, align 4",
            "emu.mid:",
            "emu.cull:",
        ]
        .into_iter()
        .map(String::from)
        .collect();
        assert_eq!(early_cull(&lines), Some((2, "%a.n".into())));
        for effect in [
            "  call void @write()",
            "  br label %a.0",
            "  %x = phi i32 [ 0, %a.0 ]",
            "  store i32 1, i32* %other, align 4",
        ] {
            lines.insert(2, effect.into());
            assert!(early_cull(&lines).is_none());
            lines.remove(2);
        }
    }
}
