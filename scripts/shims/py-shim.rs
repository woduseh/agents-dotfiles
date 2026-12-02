use std::env;
use std::path::{Path, PathBuf};
use std::process::{Command, exit};

fn find_on_path(name: &str) -> Option<PathBuf> {
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        let candidate = dir.join(name);
        if candidate.is_file() {
            return Some(candidate);
        }
    }
    None
}

fn resolve_python(bin_dir: &Path) -> PathBuf {
    let sibling = bin_dir.join("python3.exe");
    if sibling.is_file() {
        return sibling;
    }
    let fallback_py315 = PathBuf::from(r"C:\Python315\python.exe");
    if fallback_py315.is_file() {
        return fallback_py315;
    }
    if let Some(py3) = find_on_path("python3.exe") {
        return py3;
    }
    if let Some(py) = find_on_path("python.exe") {
        return py;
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
