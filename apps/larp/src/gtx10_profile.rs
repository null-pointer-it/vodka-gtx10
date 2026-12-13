//! The GTX 10 profile: what `pascal/Play-GTX10.cmd` set before starting `vodka.exe`, applied by
//! `vodka.exe` itself, so the normal VODKA launcher (or `vodka run` from anywhere) starts a GTX 10
//! as the cmd did.
//!
//! It applies when the card the layer will use (`larp_shader::emit::host::hardware_adapter`, the
//! one `LARP_ADAPTER` names or the one with the most VRAM) is a card without mesh shaders: GTX 10
//! (Pascal), GTX 9 (Maxwell), the TITANs of those, Quadro P and M, TITAN V (Volta).
//! `LARP_GTX10_PROFILE=1` applies it on any card, `=0` never.
//!
//! Two kinds of setting:
//! * [`FORCED`]: what such a card needs to run at all (no ray tracing, no 16-bit shader math, no
//!   DLSS or Streamline). These are set whatever else set them: the VODKA launcher always asks
//!   for hardware ray tracing and passes its DLSS and Streamline folders.
//! * [`DEFAULTS`]: the pack's tuning (pipeline workers, skipped and foliage pipelines, the
//!   ambient pass, the overlay). Set only where nothing else did, so an environment variable, the
//!   launcher or `Play-GTX10.cmd` still wins.
//!
//! The values are the cmd's, one for one: those that change how shaders are translated (the
//! 16-bit ones, the skipped pipelines) must match it, or a pipeline cache made under the cmd would
//! be compiled again.
//!
//! Before the title starts it also does the cmd's other step ([`meshemu_corner`], formerly
//! `meshemu-corner-maj.ps1`), and puts `ambient-live.txt` beside the exe from
//! `ambient-live-default.txt` when it is not there yet.

use std::path::{Path, PathBuf};

/// Set whatever was there: without them a GTX 10 does not run (or draws nothing).
/// `None`: removed.
const FORCED: &[(&str, Option<&str>)] = &[
    // No hardware ray tracing: every ray misses (no rainbow specks), the RT structures are not built.
    ("LARP_RT_MISS", Some("1")),
    ("LARP_RT", Some("off")),
    // No native 16-bit shader math on Pascal: VODKA's f16 translations would be refused.
    ("LARP_F16_NATIVE", Some("0")),
    ("LARP_INTERP_HIGH_HALF", Some("0")),
    // No DLSS, Streamline, Reflex or NVIDIA frame generation on a GTX card.
    ("LARP_DLSS_PATH", None),
    ("LARP_STREAMLINE_DIR", None),
    ("LARP_MFG_UNLOCKER", None),
];

/// Set only where nothing set them.
const DEFAULTS: &[(&str, &str)] = &[
    ("LARP_PIPELINE_WORKERS", "6"),
    ("LARP_WARM_MANIFEST", "0"),
    ("LARP_FG_TURN_RESET", "8"),
    (
        "LARP_SKIP_PIPELINES",
        "f22a76fcb967ee59,b58eb3ca6ee46427,f607780aa8e502d0",
    ),
    (
        "LARP_FOLIAGE_PIPELINES",
        "731a39171b568298,0689ff63c4110813,0bd4d80ad23b106b,0f50af1be3633c5d,0f879447719307b5,\
         1b452f915a65af31,1da5c48360826443,1fa93fcea4869fa8,21bd00836e1dfae5,2261729d62078bd2,\
         2eae3bf926b79044,42b6510162772158,43f1eb1e02831859,45f081396c2c59ba,5611868d96681884,\
         65f77591e75b781c,66516eaaae261850,89a622617919c92a,93b71ecaee341239,969b0dc13fe4d6a0,\
         99f5de5ca3f68845,adc5c689b0552cc2,b70dfc8aaa0649f6,cf9a75aeef0b1088,d1851dbae229da40,\
         d62bc405f614313a,d9b6b0349db3f236,e448056c76f7cba9,e4bb2bfc0f37588a,f607be37ee4fba77,\
         f9c79a2d484bd75a,fca4fd326dbece4d,fcb7cd662bb7c0fb,ff2afa5e9a460ff0",
    ),
    ("LARP_AMBIENT", "0.8"),
    ("LARP_AMBIENT_ASIDE", "1"),
    ("LARP_PERF_OVERLAY", "1"),
    ("LARP_PERF_OVERLAY_COMPACT", "1"),
];

/// Card names (lower case) without mesh shaders. Turing (GTX 16, RTX 20) and later have them.
fn lacks_mesh_shaders(name: &str) -> bool {
    let n = name.to_lowercase();
    let n = n.as_str();
    // "GTX 10xx", "GT 10xx", "GTX 9xx", "GTX TITAN X", "TITAN Xp", "TITAN V", "Quadro P4000", "Quadro M6000"
    [
        "gtx 10", "gt 10", "gtx 9", "titan x", "titan v", "quadro p", "quadro m",
    ]
    .iter()
    .any(|k| n.contains(k))
}

/// The card the layer will use, by name (None: no hardware card, or not Windows).
fn card_name() -> Option<String> {
    #[cfg(windows)]
    {
        larp_shader::emit::host::hardware_adapter().map(|(_, name, _)| name)
    }
    #[cfg(not(windows))]
    {
        None
    }
}

/// Whether the profile applies, and why (for the log).
fn wanted() -> (bool, String) {
    match std::env::var("LARP_GTX10_PROFILE")
        .ok()
        .as_deref()
        .map(str::trim)
    {
        Some("0") => return (false, "LARP_GTX10_PROFILE=0".to_owned()),
        Some("1") => return (true, "LARP_GTX10_PROFILE=1".to_owned()),
        _ => {}
    }
    match card_name() {
        Some(name) if lacks_mesh_shaders(&name) => (true, format!("{name}, no mesh shaders")),
        Some(name) => (false, format!("{name} has mesh shaders")),
        None => (false, "no hardware card found".to_owned()),
    }
}

fn set(key: &str, value: Option<&str>) {
    // SAFETY: called from `main` on the main thread before the title, the device or any worker
    // pool is started; nothing else reads or writes the environment at the same time.
    unsafe {
        match value {
            Some(v) => std::env::set_var(key, v),
            None => std::env::remove_var(key),
        }
    }
}

fn exe_dir() -> Option<PathBuf> {
    std::env::current_exe()
        .ok()?
        .parent()
        .map(Path::to_path_buf)
}

/// Applies the profile when the card wants it. `run_steps`: also the steps before a title starts
/// (meshemu corner conversion), which shader preparation does not need.
pub fn apply(run_steps: bool) {
    let (on, why) = wanted();
    if !on {
        tracing::info!(reason = %why, "GTX 10 profile: off");
        return;
    }
    let mut forced = Vec::new();
    for &(key, value) in FORCED {
        let before = std::env::var(key).ok();
        if before.as_deref() != value {
            forced.push(key);
        }
        set(key, value);
    }
    let mut defaulted = Vec::new();
    for &(key, value) in DEFAULTS {
        if std::env::var_os(key).is_none() {
            set(key, Some(value));
            defaulted.push(key);
        }
    }
    let dir = exe_dir();
    if let Some(dir) = &dir {
        if std::env::var_os("LARP_FSR_PATH").is_none() && dir.join("fsr").is_dir() {
            set("LARP_FSR_PATH", Some(&dir.join("fsr").to_string_lossy()));
            defaulted.push("LARP_FSR_PATH");
        }
        if std::env::var_os("LARP_AMBIENT_LIVE").is_none() {
            let live = dir.join("ambient-live.txt");
            let default = dir.join("ambient-live-default.txt");
            if !live.exists() && default.exists() {
                let _ = std::fs::copy(&default, &live);
            }
            if live.exists() {
                set("LARP_AMBIENT_LIVE", Some(&live.to_string_lossy()));
                defaulted.push("LARP_AMBIENT_LIVE");
            }
        }
    }
    tracing::info!(reason = %why, ?forced, ?defaulted, "GTX 10 profile: on");
    if run_steps && let Some(dir) = &dir {
        meshemu_corner(dir);
    }
}

/// The mesh shader patch converts new mesh/pixel pairs while playing but never makes their
/// "corner" version (one `DrawInstanced`, no compute pass): without this step they stay on the
/// slow way (compute pass, barrier, draw). For each pair the earlier runs dumped
/// (`meshemu\dump\<ms>_<ps>.pair`) that has a conversion (`cache\<pair>.meta10`) but no corner
/// result yet (`.cv11.dxil`, or `.cv11.no` for a pair it cannot do), `meshemu-conv corner` is run
/// once on all of them. Writes only `.cv11.*` / `.meta11` files in `meshemu\cache`. A failure
/// is logged and the title starts anyway.
fn meshemu_corner(dir: &Path) {
    let me = dir.join("meshemu");
    let dump = me.join("dump");
    let cache = me.join("cache");
    let conv = me.join("tools").join("meshemu-conv.exe");
    if !conv.is_file() || !dump.is_dir() {
        tracing::info!("meshemu corner: nothing to do (first start)");
        return;
    }
    let Ok(entries) = std::fs::read_dir(&dump) else {
        return;
    };
    let mut todo = Vec::new();
    for e in entries.flatten() {
        let path = e.path();
        if path.extension().and_then(|x| x.to_str()) != Some("pair") {
            continue;
        }
        let Some(full) = path.file_stem().and_then(|s| s.to_str()).map(str::to_owned) else {
            continue;
        };
        let parts: Vec<&str> = full.split('_').collect();
        let [ms, ps] = parts.as_slice() else { continue };
        let done = cache.join(format!("{full}.cv11.dxil")).exists()
            || cache.join(format!("{full}.cv11.no")).exists();
        if done
            || !cache.join(format!("{full}.meta10")).exists()
            || !dump.join(format!("{ms}.ms.dxil")).exists()
            || !dump.join(format!("{ps}.ps.dxil")).exists()
        {
            continue;
        }
        todo.push((full.clone(), (*ms).to_owned(), (*ps).to_owned()));
    }
    if todo.is_empty() {
        tracing::info!("meshemu corner: nothing to do");
        return;
    }
    let tmp = std::env::temp_dir().join(format!("meshemu-corner-{}", std::process::id()));
    let result = (|| -> std::io::Result<String> {
        std::fs::create_dir_all(&tmp)?;
        for (full, ms, ps) in &todo {
            std::fs::copy(
                dump.join(format!("{ms}.ms.dxil")),
                tmp.join(format!("{ms}.ms.dxil")),
            )?;
            std::fs::copy(
                dump.join(format!("{ps}.ps.dxil")),
                tmp.join(format!("{ps}.ps.dxil")),
            )?;
            std::fs::write(tmp.join(format!("{full}.pair")), b"")?;
        }
        let mut cmd = std::process::Command::new(&conv);
        cmd.arg("corner").arg(&tmp).arg(&cache);
        if me.join("wave-reads-all.txt").exists() {
            cmd.env("MESHEMU_WAVE_READS", "all");
        }
        let out = cmd.output()?;
        let text = String::from_utf8_lossy(&out.stdout).to_string()
            + &String::from_utf8_lossy(&out.stderr);
        Ok(text
            .lines()
            .rev()
            .find(|l| !l.trim().is_empty())
            .unwrap_or("")
            .to_owned())
    })();
    let _ = std::fs::remove_dir_all(&tmp);
    match result {
        Ok(last) => tracing::info!(pairs = todo.len(), result = %last, "meshemu corner"),
        Err(e) => tracing::warn!(error = %e, "meshemu corner: skipped"),
    }
}

#[cfg(test)]
mod tests {
    use super::lacks_mesh_shaders;

    #[test]
    fn cards() {
        for n in [
            "NVIDIA GeForce GTX 1080 Ti",
            "NVIDIA GeForce GTX 1060 6GB",
            "NVIDIA GeForce GT 1030",
            "NVIDIA GeForce GTX 970",
            "NVIDIA TITAN Xp",
            "NVIDIA GeForce GTX TITAN X",
            "NVIDIA TITAN V",
            "Quadro P4000",
        ] {
            assert!(lacks_mesh_shaders(n), "{n}");
        }
        for n in [
            "NVIDIA GeForce GTX 1660 SUPER",
            "NVIDIA GeForce GTX 1650",
            "NVIDIA GeForce RTX 3070",
            "NVIDIA GeForce RTX 2080 Ti",
            "AMD Radeon RX 6800 XT",
            "Intel(R) UHD Graphics",
        ] {
            assert!(!lacks_mesh_shaders(n), "{n}");
        }
    }
}
