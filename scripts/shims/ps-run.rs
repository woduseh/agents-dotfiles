use std::env;
use std::ffi::OsString;
use std::fs;
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio, exit};
use std::time::{SystemTime, UNIX_EPOCH};

const PREAMBLE: &str = "$OutputEncoding=[System.Text.UTF8Encoding]::new($false);[Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false);[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false);$env:PYTHONUTF8='1';$env:PYTHONIOENCODING='utf-8';";
const TRAILER: &str = "if (-not $?) { exit $(if ($LASTEXITCODE) { $LASTEXITCODE } else { 1 }) }";
const MAX_ENCODED_CMD_CHARS: usize = 24_000;

fn prune_stale_temp_scripts(dir: &Path) {
    let Ok(rd) = fs::read_dir(dir) else {
        return;
    };
    let now = SystemTime::now();
    let mut cleaned = 0usize;
    for ent in rd.flatten() {
        if cleaned >= 16 {
            break;
        }
        let p = ent.path();
        let is_ours = p
            .file_name()
            .and_then(|n| n.to_str())
            .map(|n| n.starts_with("ps-run-") && n.ends_with(".ps1"))
            .unwrap_or(false);
        if !is_ours {
            continue;
        }
        if let Ok(meta) = ent.metadata() {
            if let Ok(modified) = meta.modified() {
                if now
                    .duration_since(modified)
                    .map(|d| d.as_secs() > 3600)
                    .unwrap_or(false)
                {
                    let _ = fs::remove_file(&p);
                    cleaned += 1;
                }
            }
        }
    }
}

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

fn resolve_pwsh() -> Result<PathBuf, String> {
    if let Some(found) = find_on_path("pwsh.exe") {
        return Ok(found);
    }
    let prog_files = PathBuf::from(r"C:\Program Files\PowerShell\7\pwsh.exe");
    if prog_files.is_file() {
        return Ok(prog_files);
    }
    if let Some(local_app_data) = env::var_os("LOCALAPPDATA") {
        let wa = PathBuf::from(local_app_data)
            .join("Microsoft")
            .join("WindowsApps")
            .join("pwsh.exe");
        if wa.is_file() {
            return Ok(wa);
        }
    }
    Err("pwsh.exe not found on PATH, Program Files, or WindowsApps.".to_string())
}

fn build_clean_path(bin_dir: &Path) -> OsString {
    let bin_norm = bin_dir
        .to_string_lossy()
        .trim_end_matches('\\')
        .to_ascii_lowercase();
    let mut entries: Vec<PathBuf> = vec![bin_dir.to_path_buf()];
    if let Some(path_var) = env::var_os("PATH") {
        for dir in env::split_paths(&path_var) {
            let norm = dir
                .to_string_lossy()
                .trim_end_matches('\\')
                .to_ascii_lowercase();
            if !norm.is_empty() && norm != bin_norm {
                entries.push(dir);
            }
        }
    }
    env::join_paths(entries).unwrap_or_else(|_| env::var_os("PATH").unwrap_or_default())
}

fn quote_ps_arg(arg: &str) -> String {
    if matches!(arg, "&&" | "||" | ";" | "|") {
        return arg.to_string();
    }
    if !arg.is_empty()
        && arg
            .chars()
            .all(|c| c.is_alphanumeric() || matches!(c, '_' | '.' | '/' | ':' | '\\' | '-'))
    {
        return arg.to_string();
    }
    format!("'{}'", arg.replace('\'', "''"))
}

fn base64_encode(bytes: &[u8]) -> String {
    const TABLE: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::with_capacity(bytes.len().div_ceil(3) * 4);
    let mut chunks = bytes.chunks_exact(3);
    for chunk in &mut chunks {
        let (b0, b1, b2) = (chunk[0], chunk[1], chunk[2]);
        out.push(TABLE[(b0 >> 2) as usize] as char);
        out.push(TABLE[(((b0 & 0x03) << 4) | (b1 >> 4)) as usize] as char);
        out.push(TABLE[(((b1 & 0x0f) << 2) | (b2 >> 6)) as usize] as char);
        out.push(TABLE[(b2 & 0x3f) as usize] as char);
    }
    match chunks.remainder() {
        [b0] => {
            out.push(TABLE[(b0 >> 2) as usize] as char);
            out.push(TABLE[((b0 & 0x03) << 4) as usize] as char);
            out.push('=');
            out.push('=');
        }
        [b0, b1] => {
            out.push(TABLE[(b0 >> 2) as usize] as char);
            out.push(TABLE[(((b0 & 0x03) << 4) | (b1 >> 4)) as usize] as char);
            out.push(TABLE[((b1 & 0x0f) << 2) as usize] as char);
            out.push('=');
        }
        _ => {}
    }
    out
}

fn run_pwsh(cmd: &mut Command) -> ! {
    match cmd.status() {
        Ok(status) => exit(status.code().unwrap_or(1)),
        Err(e) => {
            eprintln!("ps-run: failed to launch pwsh: {e}");
            exit(1);
        }
    }
}

fn main() {
    let raw_args: Vec<OsString> = env::args_os().skip(1).collect();
    if raw_args.is_empty()
        || matches!(
            raw_args[0].to_string_lossy().as_ref(),
            "-h" | "--help"
        )
    {
        println!("Usage:");
        println!("  ps-run \"<pwsh command with &&, ||, quotes, Korean UTF-8>\"");
        println!("  ps-run -File <script.ps1> [args...]");
        println!("  ps-run --stdin");
        exit(0);
    }

    let pwsh = match resolve_pwsh() {
        Ok(p) => p,
        Err(msg) => {
            eprintln!("ps-run: {msg}");
            exit(1);
        }
    };

    let clean_path = env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(build_clean_path))
        .unwrap_or_else(|| env::var_os("PATH").unwrap_or_default());

    let first = raw_args[0].to_string_lossy();
    let first_lower = first.to_ascii_lowercase();

    if first_lower == "-file" || first_lower == "--file" {
        if raw_args.len() < 2 {
            eprintln!("ps-run: missing script path after -File");
            exit(2);
        }
        let mut cmd = Command::new(&pwsh);
        cmd.args(["-NoProfile", "-ExecutionPolicy", "Bypass", "-OutputFormat", "Text", "-File"])
            .arg(&raw_args[1])
            .args(&raw_args[2..])
            .env("PATH", &clean_path)
            .env("PYTHONUTF8", "1")
            .env("PYTHONIOENCODING", "utf-8");
        run_pwsh(&mut cmd);
    }

    if first_lower.ends_with(".ps1") && Path::new(&raw_args[0]).is_file() {
        let mut cmd = Command::new(&pwsh);
        cmd.args(["-NoProfile", "-ExecutionPolicy", "Bypass", "-OutputFormat", "Text", "-File"])
            .arg(&raw_args[0])
            .args(&raw_args[1..])
            .env("PATH", &clean_path)
            .env("PYTHONUTF8", "1")
            .env("PYTHONIOENCODING", "utf-8");
        run_pwsh(&mut cmd);
    }

    let is_stdin = first == "--stdin";
    let raw_cmd = if is_stdin {
        let mut buf = Vec::new();
        if let Err(e) = io::stdin().read_to_end(&mut buf) {
            eprintln!("ps-run: failed to read stdin: {e}");
            exit(1);
        }
        String::from_utf8_lossy(&buf).into_owned()
    } else if raw_args.len() == 1 {
        first.into_owned()
    } else {
        raw_args
            .iter()
            .map(|a| quote_ps_arg(&a.to_string_lossy()))
            .collect::<Vec<_>>()
            .join(" ")
    };

    let cleaned = raw_cmd.trim_start_matches('\u{feff}');
    if cleaned.trim().is_empty() {
        eprintln!("ps-run: empty command");
        exit(2);
    }

    let payload = format!("{PREAMBLE}\n{cleaned}\n{TRAILER}");
    let utf16le: Vec<u8> = payload
        .encode_utf16()
        .flat_map(u16::to_le_bytes)
        .collect();
    let encoded = base64_encode(&utf16le);

    if encoded.len() <= MAX_ENCODED_CMD_CHARS {
        let mut cmd = Command::new(&pwsh);
        cmd.args([
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-OutputFormat",
            "Text",
            "-EncodedCommand",
            &encoded,
        ])
        .env("PATH", &clean_path)
        .env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8");
        if is_stdin {
            cmd.stdin(Stdio::null());
        }
        run_pwsh(&mut cmd);
    }

    let tmp_dir = env::temp_dir();
    prune_stale_temp_scripts(&tmp_dir);
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0);
    let tmp_path = tmp_dir.join(format!("ps-run-{}-{}.ps1", std::process::id(), nanos));
    let mut bytes = Vec::with_capacity(payload.len() + 3);
    bytes.extend_from_slice(&[0xEF, 0xBB, 0xBF]);
    bytes.extend_from_slice(payload.as_bytes());
    if let Err(e) = fs::write(&tmp_path, bytes) {
        eprintln!("ps-run: failed to write temp script {}: {e}", tmp_path.display());
        exit(1);
    }

    let mut cmd = Command::new(&pwsh);
    cmd.args([
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-OutputFormat",
        "Text",
        "-File",
    ])
    .arg(&tmp_path)
    .env("PATH", &clean_path)
    .env("PYTHONUTF8", "1")
    .env("PYTHONIOENCODING", "utf-8");
    if is_stdin {
        cmd.stdin(Stdio::null());
    }
    let result = cmd.status();
    let _ = fs::remove_file(&tmp_path);
    match result {
        Ok(status) => exit(status.code().unwrap_or(1)),
        Err(e) => {
            eprintln!("ps-run: failed to launch pwsh: {e}");
            exit(1);
        }
    }
}
