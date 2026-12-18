use std::{fs, io::{BufRead, BufReader}, path::Path};

fn sample(line: &str) -> Option<(u64, u64)> {
    let (_, stats) = line.split_once("times between presents over ")?;
    let (frames, rest) = stats.split_once(" frames:")?;
    let (_, total) = rest.split_once("total interval ")?;
    let frames = frames.parse::<u64>().ok()?;
    let us = total.split_once(" us")?.0.parse::<u64>().ok()?;
    (frames > 0 && us > 0).then_some((frames, us))
}

fn log_files(dir: &Path) -> Option<Vec<(u64, std::path::PathBuf)>> {
    let mut files: Vec<_> = fs::read_dir(dir).ok()?.flatten().filter_map(|f| {
        let name = f.file_name();
        let start = name.to_str()?.strip_prefix("grappa-")?.strip_suffix(".log")?.parse::<u64>().ok()?;
        (f.file_type().ok()?.is_file() && start < 8_640_000_000_000_000).then(|| (start, f.path()))
    }).collect();
    files.sort_unstable_by(|a,b| b.0.cmp(&a.0));
    Some(files)
}

// Fixed location, read-only. Bound both the allocation and the IPC payload.
#[tauri::command]
pub async fn grappa_saved_log() -> Option<(u64,String)> {
    use std::io::{Read, Seek, SeekFrom};
    tauri::async_runtime::spawn_blocking(|| {
        let exe = std::env::current_exe().ok()?;
        for (start,path) in log_files(&exe.parent()?.join("logs"))?.into_iter().take(20) {
            let Ok(mut file) = fs::File::open(path) else { continue };
            let len = file.metadata().ok()?.len();
            if len == 0 { continue }
            let offset = len.saturating_sub(1024 * 1024);
            file.seek(SeekFrom::Start(offset)).ok()?;
            let mut buf = Vec::new();
            file.take(len-offset).read_to_end(&mut buf).ok()?;
            let text = String::from_utf8_lossy(&buf);
            let lines = if offset == 0 { &*text } else { text.split_once('\n')?.1 };
            return Some((start,lines.to_owned()))
        }
        None
    }).await.ok().flatten()
}

// Each host report covers a disjoint window of real frames, excluding FG.
fn history(dir: &Path) -> Option<serde_json::Value> {
    for (start, path) in log_files(dir)?.into_iter().take(20) {
        let Ok(file) = fs::File::open(path) else { continue };
        let mut frames = 0u64;
        let mut us = 0u64;
        let mut points = Vec::new();
        for line in BufReader::new(file).lines().map_while(Result::ok) {
            if let Some((count, elapsed)) = sample(&line) {
                frames = frames.checked_add(count)?;
                us = us.checked_add(elapsed)?;
                points.push((count, elapsed));
            }
        }
        if frames == 0 { continue }
        let trend: Vec<f64> = points.chunks(points.len().div_ceil(48)).map(|chunk| {
            let count: u64 = chunk.iter().map(|x| x.0).sum();
            let duration: u64 = chunk.iter().map(|x| x.1).sum();
            count as f64 * 1e6 / duration as f64
        }).collect();
        return Some(serde_json::json!({"start":start,"frames":frames,"us":us,"trend":trend}))
    }
    None
}

#[tauri::command]
pub async fn grappa_last_session() -> Option<serde_json::Value> {
    tauri::async_runtime::spawn_blocking(|| {
        history(&std::env::current_exe().ok()?.parent()?.join("logs"))
    }).await.ok().flatten()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn disjoint_samples_ignore_empty_launches_and_generated_frames() {
        let temp = tempfile::tempdir().unwrap();
        fs::write(temp.path().join("grappa-100.log"), "times between presents over 100 frames: total interval 5000000 us\nextra fps=99\ntimes between presents over 30 frames: total interval 1000000 us").unwrap();
        fs::write(temp.path().join("grappa-200.log"), "startup only").unwrap();
        let data = history(temp.path()).unwrap();
        assert_eq!(data["frames"],130);
        assert_eq!(data["us"],6000000);
        assert_eq!(data["trend"],serde_json::json!([20.0,30.0]));
    }
}
