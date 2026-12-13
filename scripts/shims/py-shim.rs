use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, exit};

fn find_on_path_non_windowsapps(name: &str, skip_dir: &Path) -> Option<PathBuf> {
    let skip_norm = skip_dir
        .to_string_lossy()
        .trim_end_matches('\\')
        .to_ascii_lowercase();
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        let norm = dir
            .to_string_lossy()
            .trim_end_matches('\\')
            .to_ascii_lowercase();
        if norm.contains("windowsapps") || norm == skip_norm {
            continue;
        }
        let candidate = dir.join(name);
        if candidate.is_file() {
            return Some(candidate);
        }
    }
    None
}

fn find_latest_system_python() -> Option<PathBuf> {
    let mut best: Option<(u32, PathBuf)> = None;
    let Ok(rd) = fs::read_dir(r"C:\") else {
        return None;
    };
    for ent in rd.flatten() {
        let name = ent.file_name();
        let Some(name_str) = name.to_str() else {
            continue;
        };
        let lower = name_str.to_ascii_lowercase();
        let Some(digits) = lower.strip_prefix("python") else {
            continue;
        };
        let Ok(ver) = digits.parse::<u32>() else {
            continue;
        };
        let cand = ent.path().join("python.exe");
        if cand.is_file() && best.as_ref().map(|(bv, _)| ver > *bv).unwrap_or(true) {
            best = Some((ver, cand));
        }
    }
    best.map(|(_, p)| p)
}

fn resolve_python(bin_dir: &Path) -> PathBuf {
    let sibling = bin_dir.join("python3.exe");
    if sibling.is_file() {
        return sibling;
    }
    if let Some(py) = find_on_path_non_windowsapps("python.exe", bin_dir) {
        return py;
    }
    if let Some(py3) = find_on_path_non_windowsapps("python3.exe", bin_dir) {
        return py3;
    }
    if let Some(sys_py) = find_latest_system_python() {
        return sys_py;
    }
    PathBuf::from("python")
}

fn main() {
    let exe = match env::current_exe() {
        Ok(p) => p,
        Err(e) => {
            eprintln!("py-shim: failed to locate current executable: {e}");
            exit(1);
        }
    };
    let Some(bin_dir) = exe.parent() else {
        eprintln!("py-shim: missing executable directory");
        exit(1);
    };
    let Some(stem) = exe.file_stem() else {
        eprintln!("py-shim: missing executable stem");
        exit(1);
    };

    let mut script = bin_dir.join(stem);
    script.set_extension("py");
    if !script.is_file() {
        eprintln!("py-shim: target script not found: {}", script.display());
        exit(2);
    }

    let python = resolve_python(bin_dir);
    let status = Command::new(&python)
        .arg(&script)
        .args(env::args_os().skip(1))
        .env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8")
        .status();

    match status {
        Ok(s) => exit(s.code().unwrap_or(1)),
        Err(e) => {
            eprintln!(
                "py-shim: failed to launch {} {}: {e}",
                python.display(),
                script.display()
            );
            exit(1);
        }
    }
}
