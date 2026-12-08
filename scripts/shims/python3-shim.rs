use std::env;
use std::ffi::OsString;
use std::os::windows::ffi::OsStringExt;
use std::os::windows::process::CommandExt;
use std::path::PathBuf;
use std::process::{Command, exit};

#[link(name = "kernel32")]
extern "system" {
    fn GetCommandLineW() -> *const u16;
}

fn extract_raw_tail() -> OsString {
    unsafe {
        let ptr = GetCommandLineW();
        if ptr.is_null() {
            return OsString::new();
        }
        let mut len = 0usize;
        while *ptr.add(len) != 0 {
            len += 1;
        }
        let wide = std::slice::from_raw_parts(ptr, len);
        let mut i = 0usize;

        while i < wide.len() && (wide[i] == b' ' as u16 || wide[i] == b'\t' as u16) {
            i += 1;
        }

        if i < wide.len() && wide[i] == b'"' as u16 {
            i += 1;
            while i < wide.len() && wide[i] != b'"' as u16 {
                i += 1;
            }
            if i < wide.len() {
                i += 1;
            }
        } else {
            while i < wide.len() && wide[i] != b' ' as u16 && wide[i] != b'\t' as u16 {
                i += 1;
            }
        }

        while i < wide.len() && (wide[i] == b' ' as u16 || wide[i] == b'\t' as u16) {
            i += 1;
        }

        OsString::from_wide(&wide[i..])
    }
}

fn resolve_real_python() -> PathBuf {
    let py315 = PathBuf::from(r"C:\Python315\python.exe");
    if py315.is_file() {
        return py315;
    }
    let self_dir = env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(|d| d.to_string_lossy().trim_end_matches('\\').to_ascii_lowercase()));

    if let Some(path_var) = env::var_os("PATH") {
        for dir in env::split_paths(&path_var) {
            let norm = dir
                .to_string_lossy()
                .trim_end_matches('\\')
                .to_ascii_lowercase();
            if norm.contains("windowsapps") {
                continue;
            }
            if self_dir.as_deref() == Some(norm.as_str()) {
                continue;
            }
            let cand = dir.join("python.exe");
            if cand.is_file() {
                return cand;
            }
        }
    }
    PathBuf::from("python.exe")
}

fn main() {
    let target = resolve_real_python();
    let tail = extract_raw_tail();
    let mut cmd = Command::new(&target);
    cmd.env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8");
    if !tail.is_empty() {
        cmd.raw_arg(tail);
    }

    match cmd.status() {
        Ok(status) => {
            exit(status.code().unwrap_or(1));
        }
        Err(err) => {
            eprintln!("python3 shim failed to launch {}: {}", target.display(), err);
            exit(1);
        }
    }
}
