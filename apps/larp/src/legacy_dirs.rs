//! Moving from `Play-GTX10.cmd` (or `vodka run` on its own) to the VODKA launcher without
//! compiling every pipeline again or losing the story saves.
//!
//! Started on its own, `vodka.exe` keeps its shader cache and data in `cache` and `data` beside
//! it when those folders exist, else in `%LOCALAPPDATA%\larp` (`larp_core::Config`). The launcher
//! passes folders of its own instead (`LARP_CACHE_DIR`, `LARP_DATA_DIR`: by default under
//! `%APPDATA%\app.skuza.vodka`), so a player who played before without it found an empty cache
//! (60,000 to 90,000 pipelines to compile again) and no saves.
//!
//! * Cache: when the folder given is empty and the one `vodka.exe` uses on its own holds a cache,
//!   that one is used in place (nothing is copied, so it works across drives and the cmd keeps
//!   sharing it).
//! * Saves: when the data folder given has no saves for the title and the other one has, they are
//!   copied once. The originals stay where they were, as a backup. The rest of the data folder is
//!   the launcher's own (its settings) and is left alone.
//!
//! `LARP_LEGACY_DIRS=0` turns both off.

use std::path::{Path, PathBuf};

/// The title's folder in the data folder (its saves are in `saves` there).
const TITLE: &str = "7952987A";

/// Where `vodka.exe` keeps `name` when nothing tells it: `<exe dir>\<name>` when that folder
/// exists (a portable install), else `%LOCALAPPDATA%\larp\<name>`. As `larp_core::Config`'s
/// default.
fn own_default(name: &str) -> Option<PathBuf> {
    let beside = std::env::current_exe().ok()?.parent()?.join(name);
    if beside.is_dir() {
        return Some(beside);
    }
    let local = std::env::var_os("LOCALAPPDATA").filter(|v| !v.is_empty())?;
    Some(PathBuf::from(local).join("larp").join(name))
}

fn given(key: &str) -> Option<PathBuf> {
    std::env::var_os(key).filter(|v| !v.is_empty()).map(PathBuf::from)
}

/// Whether `dir` holds no file at any depth (missing counts as empty). Stops at the first file.
fn is_empty(dir: &Path) -> bool {
    let Ok(entries) = std::fs::read_dir(dir) else { return true };
    for e in entries.flatten() {
        let path = e.path();
        if path.is_dir() {
            if !is_empty(&path) {
                return false;
            }
        } else {
            return false;
        }
    }
    true
}

fn same(a: &Path, b: &Path) -> bool {
    match (a.canonicalize(), b.canonicalize()) {
        (Ok(a), Ok(b)) => a == b,
        _ => a == b,
    }
}

fn set(key: &str, value: &Path) {
    // SAFETY: called from `main` on the main thread before the title, the device or any worker
    // pool is started; nothing else reads or writes the environment at the same time.
    unsafe { std::env::set_var(key, value) }
}

fn copy_tree(from: &Path, to: &Path) -> std::io::Result<u64> {
    std::fs::create_dir_all(to)?;
    let mut n = 0;
    for e in std::fs::read_dir(from)? {
        let e = e?;
        let target = to.join(e.file_name());
        if e.file_type()?.is_dir() {
            n += copy_tree(&e.path(), &target)?;
        } else if !target.exists() {
            std::fs::copy(e.path(), &target)?;
            n += 1;
        }
    }
    Ok(n)
}

/// Applies both, before anything reads `LARP_CACHE_DIR` or `LARP_DATA_DIR`. `saves`: also the
/// saves (shader preparation does not need them).
pub fn apply(saves: bool) {
    if std::env::var("LARP_LEGACY_DIRS").is_ok_and(|v| v.trim() == "0") {
        return;
    }
    if let (Some(cache), Some(own)) = (given("LARP_CACHE_DIR"), own_default("cache"))
        && !same(&cache, &own)
        && is_empty(&cache)
        && !is_empty(&own)
    {
        set("LARP_CACHE_DIR", &own);
        tracing::info!(
            given = %cache.display(),
            used = %own.display(),
            "shader cache: the folder given is empty, the one vodka.exe used before is kept"
        );
    }
    if !saves {
        return;
    }
    if let (Some(data), Some(own)) = (given("LARP_DATA_DIR"), own_default("data"))
        && !same(&data, &own)
    {
        let to = data.join(TITLE).join("saves");
        let from = own.join(TITLE).join("saves");
        if is_empty(&to) && !is_empty(&from) {
            match copy_tree(&from, &to) {
                Ok(n) => tracing::info!(
                    files = n,
                    from = %from.display(),
                    to = %to.display(),
                    "saves: copied from the folder vodka.exe used before (the originals stay there)"
                ),
                Err(e) => tracing::warn!(
                    error = %e,
                    from = %from.display(),
                    to = %to.display(),
                    "saves: could not be copied; copy them by hand"
                ),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{copy_tree, is_empty};

    #[test]
    fn empty_and_copy() {
        let root = std::env::temp_dir().join(format!("legacy-dirs-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        let a = root.join("a");
        assert!(is_empty(&a));
        std::fs::create_dir_all(a.join("x").join("y")).unwrap();
        assert!(is_empty(&a));
        std::fs::write(a.join("x").join("y").join("save1"), b"1").unwrap();
        std::fs::write(a.join("save0"), b"0").unwrap();
        assert!(!is_empty(&a));
        let b = root.join("b");
        assert_eq!(copy_tree(&a, &b).unwrap(), 2);
        assert_eq!(std::fs::read(b.join("x").join("y").join("save1")).unwrap(), b"1");
        // a second copy writes nothing over what is there
        assert_eq!(copy_tree(&a, &b).unwrap(), 0);
        let _ = std::fs::remove_dir_all(&root);
    }
}
