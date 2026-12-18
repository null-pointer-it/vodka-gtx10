use crate::{config::Config, process::Kind};
use anyhow::{Context, Result};
use std::{
    fs::{self, File},
    io::{BufWriter, Write},
    path::Path,
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

pub fn configure(cmd: &mut Command, cfg: &Config, root: &Path, kind: Kind) {
    if kind == Kind::Profile {
        return;
    }
    cmd.env("LOCALAPPDATA", root.join("state/local"))
        .env("APPDATA", root.join("state/roaming"))
        .env("LARP_AMBIENT_LIVE", root.join("ambient-live.txt"));
    for k in [
        "GRAPPA_COMPACT_CACHE",
        "GRAPPA_GEOMETRY",
        "GRAPPA_GEOMETRY_V2",
        "GRAPPA_GEOMETRY_V4",
        "GRAPPA_GEOMETRY_V5",
        "GRAPPA_INDIRECT",
        "GRAPPA_MVFG2",
        "GRAPPA_MVFG21",
        "GRAPPA_MVFG22",
        "GRAPPA_MVFG23",
        "GRAPPA_NO_PROFILE",
        "LARP_RT_MISS",
        "LARP_AMBIENT_ASIDE",
        "LARP_PERF_OVERLAY_COMPACT",
    ] {
        cmd.env(k, "1");
    }
    for k in ["LARP_DLSS_PATH", "LARP_STREAMLINE_DIR", "LARP_MFG_UNLOCKER", "LARP_DLSS_PRESET",
              "LARP_DLSS_INT8", "LARP_DLSS_INT8_DIR",
              "GRAPPA_GEOMETRY_V3", "GRAPPA_COMPUTE2", "GRAPPA_VARIANTS"] {
        cmd.env_remove(k);
    }
    for (k, v) in [
        ("LARP_SKIP_PIPELINES", "@LARP_SKIP_PIPELINES@"),
        ("LARP_FOLIAGE_PIPELINES", "@LARP_FOLIAGE_PIPELINES@"),
        ("LARP_LEGACY_DIRS", "0"),
        ("LARP_DSTORAGE_ZLIB_CAP_MB", "512"),
        ("LARP_RT", "off"),
        ("LARP_F16_NATIVE", "0"),
        ("LARP_INTERP_HIGH_HALF", "0"),
        ("LARP_PIPELINE_WORKERS", "6"),
        ("LARP_WARM_MANIFEST", "0"),
        ("LARP_FG_TURN_RESET", "24"),
        ("LARP_AMBIENT", "0.8"),
    ] {
        cmd.env(k, v);
    }
    if cfg.launch.dstorage_cache_gb.is_none() {
        cmd.env("LARP_DSTORAGE_CACHE_GB", "2");
    }
}

/// VIrage constructs "run <game> --execute" itself. Forward only the
/// remaining port flags and the title arguments after the separator.
pub fn virage(core: Command, cfg: &Config, root: &Path) -> Result<Command> {
    let exe = root.join("VIrage/virage.exe");
    anyhow::ensure!(exe.is_file() && root.join("VIrage/tools/virage.dll").is_file()
        && root.join("VIrage/tracks/virage-reference.toml").is_file(),
        "Install VIrage v0.7.2 in the VIrage folder next to GRAPPA.exe");
    let args: Vec<_> = core.get_args().collect();
    anyhow::ensure!(args.len() >= 3 && args[0] == "run" && args[2] == "--execute",
        "Unsupported GRAPPA launch arguments for VIrage");
    let mut cmd = crate::platform::command(exe);
    cmd.current_dir(root)
        .stdin(std::process::Stdio::null())
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped());
    for (key,value) in core.get_envs() {
        if let Some(v) = value { cmd.env(key,v); } else { cmd.env_remove(key); }
    }
    // The runner supplies LARP_DATA_DIR under each run. Never pass the live
    // data directory through the environment, even if the runner fails.
    cmd.env_remove("LARP_DATA_DIR").env_remove("LARP_MODS_DIR")
        .env_remove("LARP_NO_MODS").env_remove("LARP_HITCH_MS")
        .args(["--track","virage-reference","--executable"]).arg(core.get_program())
        .arg("--game").arg(args[1])
        .args(["--env-prefix","LARP_","--runs"]).arg(root.join("VIrage/runs"))
        .arg("--cache").arg(&cfg.paths.cache_dir);
    let mut prefix = "--arg=";
    for &arg in &args[3..] {
        if arg == "--" { prefix = "--title-arg="; continue; }
        let mut flag = std::ffi::OsString::from(prefix);
        flag.push(arg);
        cmd.arg(flag);
    }
    Ok(cmd)
}
// VIrage 0.7.2 hashes every directory it discovers, and rejects empty trees.
// Materialize directories only when a file needs them. Never follow links.
fn copy_settings(src: &Path, dst: &Path, profile_depth: usize) -> Result<()> {
    let meta = match fs::symlink_metadata(src) {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(()),
        other => other?,
    };
    #[cfg(windows)]
    if std::os::windows::fs::MetadataExt::file_attributes(&meta) & 0x400 != 0 {
        return Ok(());
    }
    if meta.is_dir() {
        for item in fs::read_dir(src)? {
            let item = item?;
            let name = item.file_name();
            if profile_depth == 1 && !name.to_string_lossy().starts_with("SettingsProfileSettings~") {
                continue;
            }
            copy_settings(&item.path(), &dst.join(name), profile_depth.saturating_sub(1))?;
        }
    } else if profile_depth == 0 && meta.is_file() {
        fs::create_dir_all(dst.parent().context("Missing settings parent")?)?;
        fs::copy(src,dst)?;
    }
    Ok(())
}

// GRAPPA scans both LARP_MODS_DIR and the directory beside the core.
// Never silently load unrelated native mods during an isolated benchmark.
pub fn stage_plugin(cmd: &mut Command, root: &Path, temp: &Path) -> Result<()> {
    let default = root.join("mods");
    if default.try_exists()? {
        for item in fs::read_dir(&default)? {
            let file = item?.path();
            if file.extension().and_then(|x| x.to_str()).is_some_and(|x|
                x.eq_ignore_ascii_case("dll") || x.eq_ignore_ascii_case("asi")) {
                anyhow::bail!("VIrage needs a clean mods folder. Disable {} in Mods first.",file.display());
            }
        }
    }
    let mods = temp.join("mods");
    fs::create_dir(&mods)?;
    cmd.env("LARP_MODS_DIR", &mods).env_remove("LARP_NO_MODS")
        .arg("--mods-dir").arg(&mods).arg("--no-inject");
    Ok(())
}

#[test]
fn virage_uses_private_mod_directory() -> Result<()> {
    let root = tempfile::tempdir()?;
    let tmp = tempfile::tempdir()?;
    let mut cmd = Command::new("virage.exe");
    cmd.env("LARP_NO_MODS","1");
    stage_plugin(&mut cmd,root.path(),tmp.path())?;
    let mods = tmp.path().join("mods");
    assert!(mods.is_dir());
    assert_eq!(cmd.get_args().nth(1),Some(mods.as_os_str()));
    assert!(cmd.get_envs().any(|(k,v)| k=="LARP_MODS_DIR" && v==Some(mods.as_os_str())));
    assert!(!cmd.get_envs().any(|(k,v)| k=="LARP_NO_MODS" && v.is_some()));
    fs::create_dir(root.path().join("mods"))?;
    fs::write(root.path().join("mods/other.ASI"),"")?;
    assert!(stage_plugin(&mut cmd,root.path(),tempfile::tempdir()?.path()).is_err());
    Ok(())
}

pub fn stage_virage(cmd: &mut Command, data: &Path) -> Result<tempfile::TempDir> {
    let tmp = tempfile::Builder::new().prefix("grappa-virage-").tempdir()?;
    let src = data.join("7952987A");
    let dst = tmp.path().join("7952987A");
    for (name,depth) in [("settings.ini",0),("storage/settings",0),("saves",3)] {
        copy_settings(&src.join(name), &dst.join(name), depth)
            .with_context(|| format!("Preparing VIrage settings: {name}"))?;
    }
    if dst.is_dir() {
        cmd.arg("--title-settings").arg(dst);
    }
    Ok(tmp)
}

#[test]
fn virage_omits_empty_settings_and_story_saves() -> Result<()> {
    let data = tempfile::tempdir()?;
    let src = data.path().join("7952987A");
    let profile = "saves/player/title/SettingsProfileSettings~abc";
    fs::create_dir_all(src.join("storage/settings/empty"))?;
    fs::create_dir_all(src.join(profile))?;
    fs::write(src.join("saves/player/title/story"),"progress")?;
    let mut cmd = Command::new("virage.exe");
    let empty = stage_virage(&mut cmd, data.path())?;
    assert!(!empty.path().join("7952987A").exists());
    assert_eq!(cmd.get_args().count(),0);
    fs::write(src.join("settings.ini"),"preset")?;
    let ini = stage_virage(&mut cmd,data.path())?;
    let root = ini.path().join("7952987A");
    assert_eq!(fs::read_to_string(root.join("settings.ini"))?, "preset");
    assert!(!root.join("storage").exists() && !root.join("saves").exists());
    fs::write(src.join(profile).join("language"),"en")?;
    fs::write(src.join("storage/settings/display"),"1080p")?;
    let full = stage_virage(&mut Command::new("virage.exe"),data.path())?;
    let root = full.path().join("7952987A");
    assert!(root.join(profile).join("language").is_file());
    assert!(root.join("storage/settings/display").is_file());
    assert!(!root.join("saves/player/title/story").exists());
    assert!(src.join("storage/settings/empty").is_dir());
    Ok(())
}

// VIrage 0.7.2 reports a finished capture disturbed by background load as 3.
pub fn benchmark_result(code: Option<i32>) -> (bool, String) {
    match code {
        Some(0) => (false, "VIrage complete. Open Results for run.json.".into()),
        Some(3) => (false, "VIrage finished with background load above limits. Results saved. Repeat before comparing performance.".into()),
        Some(16) => (true, "VIrage could not start because background load stayed high. Check load.jsonl in Results.".into()),
        Some(n) => (true, format!("VIrage did not complete (exit code {n}). Check Logs and run.json in Results.")),
        None => (true, "VIrage stopped without an exit code. Check Logs.".into()),
    }
}

#[test]
fn benchmark_distinguishes_contamination_from_failure() {
    assert!(!benchmark_result(Some(0)).0);
    let (failed, message) = benchmark_result(Some(3));
    assert!(!failed && message.contains("background load") && message.contains("Results saved"));
    for code in [Some(1), Some(13), Some(16), None] { assert!(benchmark_result(code).0); }
}

/// Stopping the runner must also stop the game and VIrage's load sampler.
#[cfg(windows)]
pub fn benchmark_job(child: &std::process::Child) -> Result<std::os::windows::io::OwnedHandle> {
    use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
    use windows::Win32::{Foundation::HANDLE, System::JobObjects::*};
    unsafe {
        let job = CreateJobObjectW(None, windows::core::PCWSTR::null())?;
        let owned = OwnedHandle::from_raw_handle(job.0);
        let mut info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        SetInformationJobObject(job, JobObjectExtendedLimitInformation,
            std::ptr::addr_of!(info).cast(), std::mem::size_of_val(&info) as u32)?;
        AssignProcessToJobObject(job, HANDLE(child.as_raw_handle()))?;
        Ok(owned)
    }
}

pub struct Session {
    file: BufWriter<File>,
}
fn helper(root: &Path, script: &str) -> Command {
    let mut cmd = crate::platform::command("powershell.exe");
    cmd.current_dir(root)
        .args([
            "-NonInteractive",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
        ])
        .arg(root.join("state/tools").join(script));
    cmd
}
impl Session {
    pub fn new(command: &Command) -> Result<Self> {
        let root = command.get_current_dir().context("Missing game runtime")?;
        anyhow::ensure!(
            std::env::current_exe()?
                .parent()
                .is_some_and(|p| same_file::is_same_file(p, root).unwrap_or(false)),
            "Select grappa-core.exe next to GRAPPA.exe"
        );
        let logs = root.join("logs");
        fs::create_dir_all(&logs)?;
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis();
        let path = logs.join(format!("grappa-{stamp}.log"));
        let file = BufWriter::new(File::create_new(&path)?);
        let mesh = root.join("meshemu/meshemu.log");
        if mesh.is_file() {
            fs::rename(mesh, logs.join(format!("meshemu-{stamp}.log")))?;
        }
        let _ = helper(root, "meshemu-corner-maj.ps1").output();
        Ok(Self { file })
    }
    pub fn write(&mut self, line: &str) {
        let _ = writeln!(self.file, "{line}");
    }
}
