use std::collections::HashSet;
use std::env;
use std::fs;
use std::io::{self, Read};
use std::panic::{self, AssertUnwindSafe};
use std::path::PathBuf;
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Clone, Debug, PartialEq)]
enum JsonVal {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    String(String),
    Array(Vec<JsonVal>),
    Object(Vec<(String, JsonVal)>),
}

impl JsonVal {
    fn as_str(&self) -> Option<&str> {
        match self {
            JsonVal::String(s) => Some(s.as_str()),
            _ => None,
        }
    }

    fn as_i64(&self) -> Option<i64> {
        match self {
            JsonVal::Int(n) => Some(*n),
            JsonVal::Float(f) if f.fract() == 0.0 && *f >= (i64::MIN as f64) && *f <= (i64::MAX as f64) => {
                Some(*f as i64)
            }
            _ => None,
        }
    }

    fn as_bool(&self) -> Option<bool> {
        match self {
            JsonVal::Bool(b) => Some(*b),
            _ => None,
        }
    }

    fn as_array(&self) -> Option<&[JsonVal]> {
        match self {
            JsonVal::Array(a) => Some(a.as_slice()),
            _ => None,
        }
    }

    fn as_object(&self) -> Option<&[(String, JsonVal)]> {
        match self {
            JsonVal::Object(o) => Some(o.as_slice()),
            _ => None,
        }
    }

    fn get(&self, key: &str) -> Option<&JsonVal> {
        self.as_object()?
            .iter()
            .rev()
            .find(|(k, _)| k == key)
            .map(|(_, v)| v)
    }
}

struct JsonParser<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> JsonParser<'a> {
    fn new(input: &'a str) -> Self {
        Self {
            bytes: input.as_bytes(),
            pos: 0,
        }
    }

    fn skip_ws(&mut self) {
        while self.pos < self.bytes.len() {
            match self.bytes[self.pos] {
                b' ' | b'\t' | b'\r' | b'\n' => self.pos += 1,
                _ => break,
            }
        }
    }

    fn peek(&mut self) -> Option<u8> {
        self.skip_ws();
        self.bytes.get(self.pos).copied()
    }

    fn parse(&mut self) -> Result<JsonVal, ()> {
        let v = self.parse_value()?;
        self.skip_ws();
        if self.pos == self.bytes.len() {
            Ok(v)
        } else {
            Err(())
        }
    }

    fn parse_value(&mut self) -> Result<JsonVal, ()> {
        match self.peek().ok_or(())? {
            b'n' => {
                if self.bytes[self.pos..].starts_with(b"null") {
                    self.pos += 4;
                    Ok(JsonVal::Null)
                } else {
                    Err(())
                }
            }
            b't' => {
                if self.bytes[self.pos..].starts_with(b"true") {
                    self.pos += 4;
                    Ok(JsonVal::Bool(true))
                } else {
                    Err(())
                }
            }
            b'f' => {
                if self.bytes[self.pos..].starts_with(b"false") {
                    self.pos += 5;
                    Ok(JsonVal::Bool(false))
                } else {
                    Err(())
                }
            }
            b'"' => Ok(JsonVal::String(self.parse_string()?)),
            b'[' => self.parse_array(),
            b'{' => self.parse_object(),
            b'-' | b'0'..=b'9' => self.parse_number(),
            _ => Err(()),
        }
    }

    fn parse_hex4(&mut self) -> Result<u16, ()> {
        if self.pos + 4 > self.bytes.len() {
            return Err(());
        }
        let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4]).map_err(|_| ())?;
        let val = u16::from_str_radix(hex, 16).map_err(|_| ())?;
        self.pos += 4;
        Ok(val)
    }

    fn parse_string(&mut self) -> Result<String, ()> {
        if self.bytes.get(self.pos) != Some(&b'"') {
            return Err(());
        }
        self.pos += 1;
        let mut out = String::new();
        while self.pos < self.bytes.len() {
            let b = self.bytes[self.pos];
            if b == b'"' {
                self.pos += 1;
                return Ok(out);
            }
            if b == b'\\' {
                self.pos += 1;
                let esc = *self.bytes.get(self.pos).ok_or(())?;
                self.pos += 1;
                match esc {
                    b'"' => out.push('"'),
                    b'\\' => out.push('\\'),
                    b'/' => out.push('/'),
                    b'b' => out.push('\u{0008}'),
                    b'f' => out.push('\u{000C}'),
                    b'n' => out.push('\n'),
                    b'r' => out.push('\r'),
                    b't' => out.push('\t'),
                    b'u' => {
                        let u1 = self.parse_hex4()?;
                        if (0xD800..=0xDBFF).contains(&u1) {
                            if self.pos + 2 <= self.bytes.len()
                                && self.bytes[self.pos] == b'\\'
                                && self.bytes[self.pos + 1] == b'u'
                            {
                                self.pos += 2;
                                let u2 = self.parse_hex4()?;
                                if (0xDC00..=0xDFFF).contains(&u2) {
                                    let cp = 0x10000 + (((u1 as u32 - 0xD800) << 10) | (u2 as u32 - 0xDC00));
                                    if let Some(ch) = char::from_u32(cp) {
                                        out.push(ch);
                                    } else {
                                        return Err(());
                                    }
                                } else {
                                    return Err(());
                                }
                            } else {
                                return Err(());
                            }
                        } else if let Some(ch) = char::from_u32(u1 as u32) {
                            out.push(ch);
                        } else {
                            return Err(());
                        }
                    }
                    _ => return Err(()),
                }
            } else if b < 0x20 {
                return Err(());
            } else if b < 0x80 {
                let start = self.pos;
                while self.pos < self.bytes.len() {
                    let c = self.bytes[self.pos];
                    if c == b'"' || c == b'\\' || c < 0x20 || c >= 0x80 {
                        break;
                    }
                    self.pos += 1;
                }
                let s = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|_| ())?;
                out.push_str(s);
            } else {
                let rest = std::str::from_utf8(&self.bytes[self.pos..]).map_err(|_| ())?;
                let ch = rest.chars().next().ok_or(())?;
                out.push(ch);
                self.pos += ch.len_utf8();
            }
        }
        Err(())
    }

    fn parse_number(&mut self) -> Result<JsonVal, ()> {
        let start = self.pos;
        if self.bytes.get(self.pos) == Some(&b'-') {
            self.pos += 1;
        }
        match self.bytes.get(self.pos).copied() {
            Some(b'0') => self.pos += 1,
            Some(b'1'..=b'9') => {
                while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_digit() {
                    self.pos += 1;
                }
            }
            _ => return Err(()),
        }
        let mut is_float = false;
        if self.bytes.get(self.pos) == Some(&b'.') {
            is_float = true;
            self.pos += 1;
            if !self
                .bytes
                .get(self.pos)
                .map(|b| b.is_ascii_digit())
                .unwrap_or(false)
            {
                return Err(());
            }
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_digit() {
                self.pos += 1;
            }
        }
        if matches!(self.bytes.get(self.pos), Some(b'e' | b'E')) {
            is_float = true;
            self.pos += 1;
            if matches!(self.bytes.get(self.pos), Some(b'+' | b'-')) {
                self.pos += 1;
            }
            if !self
                .bytes
                .get(self.pos)
                .map(|b| b.is_ascii_digit())
                .unwrap_or(false)
            {
                return Err(());
            }
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_digit() {
                self.pos += 1;
            }
        }
        let num_str = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|_| ())?;
        if !is_float {
            if let Ok(i) = num_str.parse::<i64>() {
                return Ok(JsonVal::Int(i));
            }
        }
        let f = num_str.parse::<f64>().map_err(|_| ())?;
        if f.is_finite() {
            Ok(JsonVal::Float(f))
        } else {
            Err(())
        }
    }

    fn parse_array(&mut self) -> Result<JsonVal, ()> {
        self.pos += 1;
        let mut items = Vec::new();
        if self.peek() == Some(b']') {
            self.pos += 1;
            return Ok(JsonVal::Array(items));
        }
        loop {
            items.push(self.parse_value()?);
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b']') => {
                    self.pos += 1;
                    return Ok(JsonVal::Array(items));
                }
                _ => return Err(()),
            }
        }
    }

    fn parse_object(&mut self) -> Result<JsonVal, ()> {
        self.pos += 1;
        let mut entries = Vec::new();
        if self.peek() == Some(b'}') {
            self.pos += 1;
            return Ok(JsonVal::Object(entries));
        }
        loop {
            if self.peek() != Some(b'"') {
                return Err(());
            }
            let key = self.parse_string()?;
            if self.peek() != Some(b':') {
                return Err(());
            }
            self.pos += 1;
            let val = self.parse_value()?;
            entries.push((key, val));
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b'}') => {
                    self.pos += 1;
                    return Ok(JsonVal::Object(entries));
                }
                _ => return Err(()),
            }
        }
    }
}

fn json_escape_into(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{0008}' => out.push_str("\\b"),
            '\u{000C}' => out.push_str("\\f"),
            c if (c as u32) < 0x20 => {
                use std::fmt::Write;
                let _ = write!(out, "\\u{:04x}", c as u32);
            }
            c => out.push(c),
        }
    }
    out.push('"');
}

fn json_serialize(val: &JsonVal, out: &mut String) {
    match val {
        JsonVal::Null => out.push_str("null"),
        JsonVal::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        JsonVal::Int(i) => {
            use std::fmt::Write;
            let _ = write!(out, "{}", i);
        }
        JsonVal::Float(f) => {
            use std::fmt::Write;
            if f.is_finite() {
                let _ = write!(out, "{}", f);
            } else {
                out.push_str("null");
            }
        }
        JsonVal::String(s) => json_escape_into(s, out),
        JsonVal::Array(arr) => {
            out.push('[');
            for (idx, item) in arr.iter().enumerate() {
                if idx > 0 {
                    out.push(',');
                }
                json_serialize(item, out);
            }
            out.push(']');
        }
        JsonVal::Object(obj) => {
            out.push('{');
            for (idx, (k, v)) in obj.iter().enumerate() {
                if idx > 0 {
                    out.push(',');
                }
                json_escape_into(k, out);
                out.push(':');
                json_serialize(v, out);
            }
            out.push('}');
        }
    }
}

fn to_json_string(val: &JsonVal) -> String {
    let mut out = String::new();
    json_serialize(val, &mut out);
    out
}

fn allow_resp() -> String {
    "{\"decision\":\"allow\"}".to_string()
}

fn deny_resp(reason: &str) -> String {
    to_json_string(&JsonVal::Object(vec![
        ("decision".to_string(), JsonVal::String("deny".to_string())),
        ("reason".to_string(), JsonVal::String(reason.to_string())),
    ]))
}

fn overwrite_resp(args: &[(String, JsonVal)], updates: Vec<(String, JsonVal)>) -> String {
    let existing: HashSet<&str> = args.iter().map(|(k, _)| k.as_str()).collect();
    let filtered: Vec<(String, JsonVal)> = updates
        .into_iter()
        .filter(|(k, _)| existing.contains(k.as_str()))
        .collect();
    if filtered.is_empty() {
        return allow_resp();
    }
    to_json_string(&JsonVal::Object(vec![
        ("decision".to_string(), JsonVal::String("allow".to_string())),
        ("overwrite".to_string(), JsonVal::Object(filtered)),
    ]))
}

fn now_unix_nanos() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0)
}

fn home_dir() -> Option<PathBuf> {
    env::var_os("USERPROFILE")
        .or_else(|| env::var_os("HOME"))
        .map(PathBuf::from)
}

fn state_dir() -> PathBuf {
    if let Some(local) = env::var_os("LOCALAPPDATA") {
        return PathBuf::from(local).join("agy-hook").join("state");
    }
    env::temp_dir().join("agy-hook").join("state")
}

fn tmp_script_dir() -> PathBuf {
    if let Some(local) = env::var_os("LOCALAPPDATA") {
        return PathBuf::from(local).join("agy-hook").join("tmp");
    }
    env::temp_dir().join("agy-hook").join("tmp")
}

fn sanitize_id(id: &str) -> String {
    let s: String = id
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || c == '-' || c == '_' {
                c
            } else {
                '_'
            }
        })
        .collect();
    if s.is_empty() {
        "default".to_string()
    } else {
        s
    }
}

fn is_state_skipped(conv_id: &str) -> bool {
    conv_id.is_empty() || conv_id == "11111111-1111-1111-1111-111111111111"
}

struct SessionState {
    delete_disabled: HashSet<String>,
    dead_tasks: HashSet<String>,
}

impl SessionState {
    fn load(conv_id: &str) -> Self {
        let mut st = SessionState {
            delete_disabled: HashSet::new(),
            dead_tasks: HashSet::new(),
        };
        if conv_id.is_empty() {
            return st;
        }
        let path = state_dir().join(format!("{}.tsv", sanitize_id(conv_id)));
        let Ok(content) = fs::read_to_string(path) else {
            return st;
        };
        for line in content.lines() {
            let parts: Vec<&str> = line.split('\t').collect();
            if parts.is_empty() {
                continue;
            }
            match parts[0] {
                "D" if parts.len() == 2 => {
                    st.delete_disabled.insert(parts[1].to_ascii_lowercase());
                }
                "K" if parts.len() == 2 => {
                    st.dead_tasks.insert(parts[1].to_string());
                }
                _ => {}
            }
        }
        st
    }

    fn save(&self, conv_id: &str) {
        if conv_id.is_empty() {
            return;
        }
        let dir = state_dir();
        if fs::create_dir_all(&dir).is_err() {
            return;
        }
        let path = dir.join(format!("{}.tsv", sanitize_id(conv_id)));
        let mut out = String::new();
        for d in &self.delete_disabled {
            out.push_str(&format!("D\t{}\n", d.replace(['\t', '\r', '\n'], "")));
        }
        for k in &self.dead_tasks {
            out.push_str(&format!("K\t{}\n", k.replace(['\t', '\r', '\n'], "")));
        }
        let _ = fs::write(path, out);
    }
}

fn encode_utf16le_base64(text: &str) -> String {
    const TABLE: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut bytes = Vec::with_capacity(text.len() * 2);
    for unit in text.encode_utf16() {
        bytes.extend_from_slice(&unit.to_le_bytes());
    }
    let mut out = String::with_capacity((bytes.len() + 2) / 3 * 4);
    for chunk in bytes.chunks(3) {
        let b0 = chunk[0] as u32;
        let b1 = if chunk.len() > 1 { chunk[1] as u32 } else { 0 };
        let b2 = if chunk.len() > 2 { chunk[2] as u32 } else { 0 };
        let triple = (b0 << 16) | (b1 << 8) | b2;
        out.push(TABLE[((triple >> 18) & 0x3F) as usize] as char);
        out.push(TABLE[((triple >> 12) & 0x3F) as usize] as char);
        if chunk.len() > 1 {
            out.push(TABLE[((triple >> 6) & 0x3F) as usize] as char);
        } else {
            out.push('=');
        }
        if chunk.len() > 2 {
            out.push(TABLE[(triple & 0x3F) as usize] as char);
        } else {
            out.push('=');
        }
    }
    out
}

fn try_here_string_open(bytes: &[u8], i: usize) -> Option<(u8, usize)> {
    if bytes.get(i) != Some(&b'@') {
        return None;
    }
    let q = match bytes.get(i + 1) {
        Some(&b'\'') => b'\'',
        Some(&b'"') => b'"',
        _ => return None,
    };
    let mut j = i + 2;
    while j < bytes.len() && (bytes[j] == b' ' || bytes[j] == b'\t') {
        j += 1;
    }
    if bytes.get(j) == Some(&b'\r') && bytes.get(j + 1) == Some(&b'\n') {
        Some((q, j + 2))
    } else if bytes.get(j) == Some(&b'\n') {
        Some((q, j + 1))
    } else {
        None
    }
}

fn consume_here_string(bytes: &[u8], mut i: usize, quote: u8) -> usize {
    let mut at_line_start = true;
    while i < bytes.len() {
        if at_line_start && bytes[i] == quote && bytes.get(i + 1) == Some(&b'@') {
            return i + 2;
        }
        at_line_start = bytes[i] == b'\n';
        i += 1;
    }
    bytes.len()
}

fn is_ps_comment_start(bytes: &[u8], i: usize) -> bool {
    bytes.get(i) == Some(&b'#')
        && (i == 0
            || matches!(
                bytes[i - 1],
                b' ' | b'\t' | b'\r' | b'\n' | b';' | b'|' | b'&' | b'(' | b'{'
            ))
}

fn has_unquoted_heredoc(cmd: &str) -> bool {
    let bytes = cmd.as_bytes();
    let mut i = 0usize;
    let mut in_sq = false;
    let mut in_dq = false;
    while i < bytes.len() {
        let b = bytes[i];
        if in_sq {
            if b == b'\'' {
                if bytes.get(i + 1) == Some(&b'\'') {
                    i += 2;
                    continue;
                }
                in_sq = false;
            }
            i += 1;
            continue;
        }
        if in_dq {
            if b == b'`' {
                i += if i + 1 < bytes.len() { 2 } else { 1 };
                continue;
            }
            if b == b'"' {
                if bytes.get(i + 1) == Some(&b'"') {
                    i += 2;
                    continue;
                }
                in_dq = false;
            }
            i += 1;
            continue;
        }
        if let Some((q, body_start)) = try_here_string_open(bytes, i) {
            let end = consume_here_string(bytes, body_start, q);
            let body_end = end.saturating_sub(2);
            if body_end > body_start && is_piped_to_ps_shell(cmd, end) {
                if has_unquoted_heredoc(&cmd[body_start..body_end]) {
                    return true;
                }
            }
            i = end;
            continue;
        }
        if is_ps_comment_start(bytes, i) {
            while i < bytes.len() && bytes[i] != b'\n' {
                i += 1;
            }
            continue;
        }
        match b {
            b'`' => {
                i += if i + 1 < bytes.len() { 2 } else { 1 };
            }
            b'\'' => {
                in_sq = true;
                i += 1;
            }
            b'"' => {
                in_dq = true;
                i += 1;
            }
            b'<' if bytes.get(i + 1) == Some(&b'<') => {
                let mut j = i + 2;
                if bytes.get(j) == Some(&b'-') {
                    j += 1;
                }
                while j < bytes.len() && (bytes[j] == b' ' || bytes[j] == b'\t') {
                    j += 1;
                }
                if j < bytes.len() && (bytes[j] == b'\'' || bytes[j] == b'"') {
                    let quote = bytes[j];
                    j += 1;
                    let start = j;
                    while j < bytes.len()
                        && (bytes[j].is_ascii_alphanumeric() || bytes[j] == b'_')
                    {
                        j += 1;
                    }
                    if j > start && bytes.get(j) == Some(&quote) {
                        return true;
                    }
                } else if j < bytes.len() && (bytes[j].is_ascii_alphabetic() || bytes[j] == b'_') {
                    let start = j;
                    while j < bytes.len()
                        && (bytes[j].is_ascii_alphanumeric() || bytes[j] == b'_')
                    {
                        j += 1;
                    }
                    let word = &cmd[start..j];
                    if word.chars().all(|c| c.is_ascii_uppercase() || c == '_' || c.is_ascii_digit())
                        && word.len() >= 2
                    {
                        return true;
                    }
                }
                i += 2;
            }
            _ => i += 1,
        }
    }
    false
}

fn is_piped_to_ps_shell(cmd: &str, after_here_string: usize) -> bool {
    let rest = cmd.get(after_here_string..).unwrap_or("").trim_start();
    let Some(after_pipe) = rest.strip_prefix('|') else {
        return false;
    };
    if after_pipe.starts_with('|') {
        return false;
    }
    let (head, _) = split_head_and_tail(after_pipe);
    matches!(
        head_basename_lower(head).as_str(),
        "ps-run" | "ps-run.exe" | "pwsh" | "pwsh.exe" | "powershell" | "powershell.exe"
    )
}

fn has_ps51_broken_python_inline(cmd: &str) -> bool {
    let (head, tail) = split_head_and_tail(cmd);
    let head_base = head_basename_lower(head);
    if !matches!(
        head_base.as_str(),
        "python" | "python.exe" | "python3" | "python3.exe"
    ) {
        return false;
    }
    let mut rest = tail.trim_start();
    loop {
        if let Some(after) = rest.strip_prefix("-c") {
            if after.is_empty() || after.starts_with(|c: char| c.is_ascii_whitespace()) {
                rest = after.trim_start();
                break;
            }
            return false;
        }
        if rest.starts_with('-') {
            let Some(ws) = rest.find(|c: char| c.is_ascii_whitespace()) else {
                return false;
            };
            rest = rest[ws..].trim_start();
            continue;
        }
        return false;
    }
    if !rest.starts_with('"') {
        return false;
    }
    let bytes = rest.as_bytes();
    let mut i = 1usize;
    while i < bytes.len() {
        match bytes[i] {
            b'\n' => return true,
            b'\\' if bytes.get(i + 1) == Some(&b'"') => return true,
            b'`' => i += if i + 1 < bytes.len() { 2 } else { 1 },
            b'"' => {
                if bytes.get(i + 1) == Some(&b'"') {
                    i += 2;
                } else {
                    return false;
                }
            }
            _ => i += 1,
        }
    }
    false
}

fn write_temp_pwsh_script(payload: &str) -> Option<PathBuf> {
    let dir = tmp_script_dir();
    fs::create_dir_all(&dir).ok()?;
    if let Ok(rd) = fs::read_dir(&dir) {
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
                .map(|n| n.starts_with("cmd-") && n.ends_with(".ps1"))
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
    let path = dir.join(format!("cmd-{}-{}.ps1", std::process::id(), now_unix_nanos()));
    let mut bytes = Vec::with_capacity(payload.len() + 3);
    bytes.extend_from_slice(&[0xEF, 0xBB, 0xBF]);
    bytes.extend_from_slice(payload.as_bytes());
    fs::write(&path, bytes).ok()?;
    Some(path)
}

fn rg_flag_takes_value(flag: &str) -> bool {
    matches!(
        flag,
        "-A" | "-B"
            | "-C"
            | "-E"
            | "-f"
            | "-g"
            | "-j"
            | "-m"
            | "-M"
            | "-r"
            | "-t"
            | "-T"
            | "-e"
            | "--after-context"
            | "--before-context"
            | "--context"
            | "--encoding"
            | "--file"
            | "--glob"
            | "--iglob"
            | "--threads"
            | "--max-count"
            | "--max-columns"
            | "--max-depth"
            | "--max-filesize"
            | "--replace"
            | "--type"
            | "--type-not"
            | "--type-add"
            | "--type-clear"
            | "--regexp"
            | "--color"
            | "--colors"
            | "--context-separator"
            | "--field-context-separator"
            | "--field-match-separator"
            | "--hostname-bin"
            | "--path-separator"
            | "--pre"
            | "--pre-glob"
            | "--sort"
            | "--sortr"
            | "--engine"
    )
}

fn find_rg_unexpanded_glob_path(cmd: &str) -> Option<String> {
    let toks = parse_simple_tokens(cmd)?;
    if toks.len() < 2 {
        return None;
    }
    let head = head_basename_lower(&toks[0]);
    if head != "rg" && head != "rg.exe" {
        return None;
    }
    let mut has_explicit_pattern = false;
    let mut after_double_dash = false;
    let mut positionals: Vec<&str> = Vec::new();
    let mut i = 1usize;
    while i < toks.len() {
        let t = toks[i].as_str();
        if after_double_dash {
            positionals.push(t);
            i += 1;
            continue;
        }
        if t == "--" {
            after_double_dash = true;
            i += 1;
            continue;
        }
        if t == "-e" || t == "--regexp" || t == "-f" || t == "--file" {
            has_explicit_pattern = true;
            i += 2;
            continue;
        }
        if t.starts_with("--regexp=") || t.starts_with("--file=") {
            has_explicit_pattern = true;
            i += 1;
            continue;
        }
        if t.starts_with('-') && t.len() > 1 {
            if !t.contains('=') && rg_flag_takes_value(t) {
                i += 2;
            } else {
                i += 1;
            }
            continue;
        }
        positionals.push(t);
        i += 1;
    }
    let path_start = if has_explicit_pattern { 0 } else { 1 };
    for &p in positionals.iter().skip(path_start) {
        if p.contains('*') || p.contains('?') {
            return Some(p.to_string());
        }
    }
    None
}

fn has_unquoted_and_or(cmd: &str) -> bool {
    let bytes = cmd.as_bytes();
    let mut i = 0usize;
    let mut in_sq = false;
    let mut in_dq = false;
    while i < bytes.len() {
        let b = bytes[i];
        if in_sq {
            if b == b'\'' {
                if bytes.get(i + 1) == Some(&b'\'') {
                    i += 2;
                    continue;
                }
                in_sq = false;
            }
            i += 1;
            continue;
        }
        if in_dq {
            if b == b'`' {
                i += if i + 1 < bytes.len() { 2 } else { 1 };
                continue;
            }
            if b == b'"' {
                if bytes.get(i + 1) == Some(&b'"') {
                    i += 2;
                    continue;
                }
                in_dq = false;
            }
            i += 1;
            continue;
        }
        if let Some((q, body_start)) = try_here_string_open(bytes, i) {
            i = consume_here_string(bytes, body_start, q);
            continue;
        }
        if is_ps_comment_start(bytes, i) {
            while i < bytes.len() && bytes[i] != b'\n' {
                i += 1;
            }
            continue;
        }
        match b {
            b'`' => {
                i += if i + 1 < bytes.len() { 2 } else { 1 };
            }
            b'\'' => {
                in_sq = true;
                i += 1;
            }
            b'"' => {
                in_dq = true;
                i += 1;
            }
            b'&' if bytes.get(i + 1) == Some(&b'&') => return true,
            b'|' if bytes.get(i + 1) == Some(&b'|') => return true,
            _ => i += 1,
        }
    }
    false
}

fn split_head_and_tail(cmd: &str) -> (&str, &str) {
    let trimmed = cmd.trim_start();
    if trimmed.is_empty() {
        return ("", "");
    }
    if let Some(rest) = trimmed.strip_prefix('"') {
        if let Some(end_q) = rest.find('"') {
            return (&rest[..end_q], rest[end_q + 1..].trim_start());
        }
    }
    if let Some(idx) = trimmed.find(|c: char| c.is_ascii_whitespace()) {
        (&trimmed[..idx], trimmed[idx..].trim_start())
    } else {
        (trimmed, "")
    }
}

fn head_basename_lower(head: &str) -> String {
    let unquoted = head.trim_matches('"').trim_matches('\'');
    let base = unquoted.rsplit(['\\', '/']).next().unwrap_or(unquoted);
    base.to_ascii_lowercase()
}

fn parse_simple_tokens(cmd: &str) -> Option<Vec<String>> {
    let mut tokens = Vec::new();
    let mut cur = String::new();
    let mut in_sq = false;
    let mut in_dq = false;
    let mut has_tok = false;
    let mut chars = cmd.chars().peekable();
    while let Some(ch) = chars.next() {
        if in_sq {
            if ch == '\'' {
                if chars.peek() == Some(&'\'') {
                    chars.next();
                    cur.push('\'');
                } else {
                    in_sq = false;
                }
            } else {
                cur.push(ch);
            }
            continue;
        }
        if in_dq {
            if ch == '`' {
                if let Some(n) = chars.next() {
                    cur.push(n);
                }
            } else if ch == '"' {
                if chars.peek() == Some(&'"') {
                    chars.next();
                    cur.push('"');
                } else {
                    in_dq = false;
                }
            } else if ch == '$' {
                return None;
            } else {
                cur.push(ch);
            }
            continue;
        }
        match ch {
            '\'' => {
                in_sq = true;
                has_tok = true;
            }
            '"' => {
                in_dq = true;
                has_tok = true;
            }
            '|' | ';' | '&' | '>' | '<' | '$' | '{' | '}' | '\n' | '\r' => return None,
            c if c.is_ascii_whitespace() => {
                if has_tok {
                    tokens.push(std::mem::take(&mut cur));
                    has_tok = false;
                }
            }
            c => {
                cur.push(c);
                has_tok = true;
            }
        }
    }
    if in_sq || in_dq {
        return None;
    }
    if has_tok {
        tokens.push(cur);
    }
    Some(tokens)
}

fn quote_cli_arg(s: &str) -> String {
    if !s.is_empty()
        && s.chars()
            .all(|c| c.is_ascii_alphanumeric() || matches!(c, '_' | '.' | '/' | ':' | '\\' | '-'))
    {
        s.to_string()
    } else if !s.chars().any(|c| (c as u32) < 0x20) {
        format!("'{}'", s.replace('\'', "''"))
    } else {
        let mut out = String::with_capacity(s.len() + 4);
        out.push('"');
        for c in s.chars() {
            match c {
                '`' => out.push_str("``"),
                '"' => out.push_str("`\""),
                '$' => out.push_str("`$"),
                '\n' => out.push_str("`n"),
                '\r' => out.push_str("`r"),
                '\t' => out.push_str("`t"),
                _ => out.push(c),
            }
        }
        out.push('"');
        out
    }
}

fn try_rewrite_es(cmd: &str) -> Option<String> {
    let toks = parse_simple_tokens(cmd)?;
    if toks.is_empty() {
        return None;
    }
    let head = head_basename_lower(&toks[0]);
    if head != "es" && head != "es.exe" {
        return None;
    }
    if toks.len() == 1 {
        return Some("fd".to_string());
    }

    let mut limit_val: Option<String> = None;
    let mut path_val: Option<String> = None;
    let mut terms: Vec<String> = Vec::new();
    let mut i = 1usize;
    while i < toks.len() {
        let t = &toks[i];
        let low = t.to_ascii_lowercase();
        if low == "-n" {
            let v = toks.get(i + 1)?.clone();
            if v.parse::<u32>().is_err() {
                return None;
            }
            limit_val = Some(v);
            i += 2;
        } else if low == "-path" {
            let v = toks.get(i + 1)?.clone();
            if v.contains(',') || v.contains('*') || v.contains('?') {
                return None;
            }
            path_val = Some(v);
            i += 2;
        } else if t.starts_with('-') || t.starts_with('/') {
            return None;
        } else {
            terms.push(t.clone());
            i += 1;
        }
    }

    if terms.len() > 1 {
        return None;
    }

    let term = match terms.pop() {
        None => {
            let mut parts = vec!["fd".to_string()];
            if let Some(lim) = limit_val {
                parts.push(format!("--max-results {}", lim));
            }
            if let Some(p) = path_val {
                parts.push(".".to_string());
                parts.push(quote_cli_arg(&p));
            }
            return Some(parts.join(" "));
        }
        Some(t) => t,
    };

    if term.chars().any(|c| (c as u32) < 0x20) {
        return None;
    }

    if let Some(ext) = term.strip_prefix("*.") {
        if !ext.is_empty() && ext.chars().all(|c| c.is_ascii_alphanumeric()) {
            let mut parts = vec!["fd".to_string()];
            if let Some(lim) = limit_val {
                parts.push(format!("--max-results {}", lim));
            }
            parts.push(format!("-e {}", ext.to_ascii_lowercase()));
            if let Some(p) = path_val {
                parts.push(".".to_string());
                parts.push(quote_cli_arg(&p));
            }
            return Some(parts.join(" "));
        }
    }

    if term.contains('*') || term.contains('?') {
        let mut parts = vec!["fd".to_string()];
        if let Some(lim) = limit_val {
            parts.push(format!("--max-results {}", lim));
        }
        parts.push("-g".to_string());
        parts.push("--".to_string());
        parts.push(quote_cli_arg(&term));
        if let Some(p) = path_val {
            parts.push(quote_cli_arg(&p));
        }
        return Some(parts.join(" "));
    }

    if term
        .chars()
        .any(|c| matches!(c, '[' | ']' | '(' | ')' | '+' | '{' | '}' | '\\' | '^' | '$'))
    {
        let mut parts = vec!["fd".to_string()];
        if let Some(lim) = limit_val {
            parts.push(format!("--max-results {}", lim));
        }
        parts.push("-F".to_string());
        parts.push("--".to_string());
        parts.push(quote_cli_arg(&term));
        if let Some(p) = path_val {
            parts.push(quote_cli_arg(&p));
        }
        return Some(parts.join(" "));
    }

    let mut parts = vec!["fd".to_string()];
    if let Some(lim) = limit_val {
        parts.push(format!("--max-results {}", lim));
    }
    parts.push("--".to_string());
    parts.push(quote_cli_arg(&term));
    if let Some(p) = path_val {
        parts.push(quote_cli_arg(&p));
    }
    Some(parts.join(" "))
}

fn try_rewrite_gci_to_fd(cmd: &str) -> Option<String> {
    let toks = parse_simple_tokens(cmd)?;
    if toks.is_empty() {
        return None;
    }
    let head = toks[0].to_ascii_lowercase();
    if head != "get-childitem" && head != "gci" {
        return None;
    }
    let mut has_recurse = false;
    let mut path_val: Option<String> = None;
    let mut filter_val: Option<String> = None;
    let mut only_files = false;
    let mut only_dirs = false;
    let mut depth_val: Option<String> = None;

    let mut i = 1usize;
    while i < toks.len() {
        let t = &toks[i];
        let low = t.to_ascii_lowercase();
        if low == "-recurse" || low == "-r" || low == "-rec" {
            has_recurse = true;
            i += 1;
        } else if low == "-file" {
            only_files = true;
            i += 1;
        } else if low == "-directory" || low == "-dir" || low == "-ad" {
            only_dirs = true;
            i += 1;
        } else if low == "-name" {
            i += 1;
        } else if low == "-path" || low == "-literalpath" {
            let v = toks.get(i + 1)?.clone();
            if v.contains(',') || v.contains('*') {
                return None;
            }
            path_val = Some(v);
            i += 2;
        } else if low == "-filter" || low == "-include" {
            let v = toks.get(i + 1)?.clone();
            if v.contains(',') {
                return None;
            }
            filter_val = Some(v);
            i += 2;
        } else if low == "-depth" {
            let v = toks.get(i + 1)?.clone();
            if v.parse::<u32>().is_err() {
                return None;
            }
            depth_val = Some(v);
            i += 2;
        } else if t.starts_with('-') {
            return None;
        } else if path_val.is_none() {
            if t.contains(',') || t.contains('*') {
                return None;
            }
            path_val = Some(t.clone());
            i += 1;
        } else {
            return None;
        }
    }

    if !has_recurse || (only_files && only_dirs) {
        return None;
    }

    let mut parts = vec!["fd".to_string()];
    if only_files {
        parts.push("-t f".to_string());
    } else if only_dirs {
        parts.push("-t d".to_string());
    }
    if let Some(d) = depth_val {
        parts.push(format!("-d {}", d));
    }
    if let Some(f) = filter_val {
        parts.push("-g".to_string());
        parts.push("--".to_string());
        parts.push(quote_cli_arg(&f));
        if let Some(p) = path_val {
            parts.push(quote_cli_arg(&p));
        }
    } else if let Some(p) = path_val {
        parts.push(".".to_string());
        parts.push(quote_cli_arg(&p));
    }
    Some(parts.join(" "))
}

fn try_rewrite_select_string_to_rg(cmd: &str) -> Option<String> {
    let toks = parse_simple_tokens(cmd)?;
    if toks.is_empty() {
        return None;
    }
    let head = toks[0].to_ascii_lowercase();
    if head != "select-string" && head != "sls" {
        return None;
    }
    let mut path_val: Option<String> = None;
    let mut pattern_val: Option<String> = None;
    let mut simple_match = false;
    let mut case_sensitive = false;
    let mut list_only = false;

    let mut i = 1usize;
    while i < toks.len() {
        let t = &toks[i];
        let low = t.to_ascii_lowercase();
        if low == "-path" || low == "-literalpath" {
            let v = toks.get(i + 1)?.clone();
            if v.contains(',') {
                return None;
            }
            path_val = Some(v);
            i += 2;
        } else if low == "-pattern" {
            let v = toks.get(i + 1)?.clone();
            if v.contains(',') {
                return None;
            }
            pattern_val = Some(v);
            i += 2;
        } else if low == "-simplematch" {
            simple_match = true;
            i += 1;
        } else if low == "-casesensitive" {
            case_sensitive = true;
            i += 1;
        } else if low == "-list" {
            list_only = true;
            i += 1;
        } else if t.starts_with('-') {
            return None;
        } else if pattern_val.is_none() {
            pattern_val = Some(t.clone());
            i += 1;
        } else if path_val.is_none() {
            path_val = Some(t.clone());
            i += 1;
        } else {
            return None;
        }
    }

    let pattern = pattern_val?;
    if pattern.is_empty() {
        return None;
    }

    let mut parts = vec!["rg".to_string(), "-n".to_string(), "-H".to_string()];
    if !case_sensitive {
        parts.push("-i".to_string());
    }
    if simple_match {
        parts.push("-F".to_string());
    }
    if list_only {
        parts.push("-l".to_string());
    }

    let mut search_target: Option<String> = None;
    if let Some(p) = path_val {
        if p.contains('*') || p.contains('?') {
            let norm = p.replace('/', "\\");
            if let Some(idx) = norm.rfind('\\') {
                let dir = &norm[..idx];
                let glob = &norm[idx + 1..];
                if glob.is_empty() {
                    return None;
                }
                parts.push("-g".to_string());
                parts.push(quote_cli_arg(glob));
                if !dir.is_empty() && !dir.contains('*') && !dir.contains('?') {
                    search_target = Some(dir.to_string());
                }
            } else {
                parts.push("-g".to_string());
                parts.push(quote_cli_arg(&p));
            }
        } else {
            search_target = Some(p);
        }
    }

    parts.push("--".to_string());
    parts.push(quote_cli_arg(&pattern));
    if let Some(tgt) = search_target {
        parts.push(quote_cli_arg(&tgt));
    }
    Some(parts.join(" "))
}

fn is_ps_type_cast(tok: &str) -> bool {
    if tok.len() < 3 || !tok.starts_with('[') || !tok.ends_with(']') || tok.contains('$') {
        return false;
    }
    let mut depth = 0i32;
    for (idx, b) in tok.bytes().enumerate() {
        match b {
            b'[' => depth += 1,
            b']' => {
                depth -= 1;
                if depth < 0 {
                    return false;
                }
                if depth == 0 && idx + 1 == tok.len() {
                    return true;
                }
            }
            _ => {}
        }
    }
    false
}

fn rewrite_command_heads(cmd: &str, py3_replacement: Option<&str>) -> String {
    let bytes = cmd.as_bytes();
    let mut out = String::with_capacity(cmd.len() + 32);
    let mut i = 0usize;
    let mut in_sq = false;
    let mut in_dq = false;
    let mut at_cmd_head = true;
    let mut can_assign = true;
    let mut after_type_cast = false;

    while i < bytes.len() {
        let b = bytes[i];
        if in_sq {
            let ch = cmd[i..].chars().next().unwrap();
            out.push(ch);
            if ch == '\'' {
                if bytes.get(i + 1) == Some(&b'\'') {
                    out.push('\'');
                    i += 2;
                    continue;
                }
                in_sq = false;
            }
            i += ch.len_utf8();
            continue;
        }
        if in_dq {
            let ch = cmd[i..].chars().next().unwrap();
            out.push(ch);
            if ch == '`' {
                if let Some(next_ch) = cmd[i + ch.len_utf8()..].chars().next() {
                    out.push(next_ch);
                    i += ch.len_utf8() + next_ch.len_utf8();
                    continue;
                }
            } else if ch == '"' {
                if bytes.get(i + 1) == Some(&b'"') {
                    out.push('"');
                    i += 2;
                    continue;
                }
                in_dq = false;
            }
            i += ch.len_utf8();
            continue;
        }

        if let Some((q, body_start)) = try_here_string_open(bytes, i) {
            let end = consume_here_string(bytes, body_start, q);
            out.push_str(&cmd[i..end]);
            at_cmd_head = false;
            can_assign = false;
            after_type_cast = false;
            i = end;
            continue;
        }
        if is_ps_comment_start(bytes, i) {
            let start = i;
            while i < bytes.len() && bytes[i] != b'\n' {
                i += 1;
            }
            out.push_str(&cmd[start..i]);
            continue;
        }
        if b == b'`' {
            out.push('`');
            i += 1;
            if i < bytes.len() {
                let next_ch = cmd[i..].chars().next().unwrap();
                out.push(next_ch);
                i += next_ch.len_utf8();
            }
            at_cmd_head = false;
            can_assign = false;
            after_type_cast = false;
            continue;
        }
        if b == b'\'' {
            in_sq = true;
            at_cmd_head = false;
            can_assign = false;
            after_type_cast = false;
            out.push('\'');
            i += 1;
            continue;
        }
        if b == b'"' {
            in_dq = true;
            at_cmd_head = false;
            can_assign = false;
            after_type_cast = false;
            out.push('"');
            i += 1;
            continue;
        }
        if b == b' ' || b == b'\t' || b == b'\r' {
            out.push(b as char);
            i += 1;
            continue;
        }
        if b == b'\n' {
            out.push('\n');
            i += 1;
            at_cmd_head = true;
            can_assign = true;
            after_type_cast = false;
            continue;
        }
        if matches!(b, b';' | b'|' | b'&' | b'{' | b'(') {
            out.push(b as char);
            if (b == b'|' && bytes.get(i + 1) == Some(&b'|'))
                || (b == b'&' && bytes.get(i + 1) == Some(&b'&'))
            {
                out.push(b as char);
                i += 2;
            } else {
                i += 1;
            }
            at_cmd_head = true;
            can_assign = true;
            after_type_cast = false;
            continue;
        }
        if b == b'}' || b == b')' {
            out.push(b as char);
            i += 1;
            at_cmd_head = false;
            can_assign = false;
            after_type_cast = false;
            continue;
        }
        if b == b'=' && can_assign && bytes.get(i + 1) != Some(&b'=') {
            out.push('=');
            i += 1;
            at_cmd_head = true;
            can_assign = true;
            after_type_cast = false;
            continue;
        }

        if at_cmd_head {
            let start = i;
            let is_assign_lhs = bytes[start] == b'$' || bytes[start] == b'[';
            while i < bytes.len()
                && !matches!(
                    bytes[i],
                    b' ' | b'\t' | b'\r' | b'\n' | b';' | b'|' | b'&' | b'\'' | b'"' | b'(' | b')' | b'{' | b'}'
                )
                && (!is_assign_lhs || bytes[i] != b'=')
            {
                i += 1;
            }
            let tok = &cmd[start..i];
            if tok.starts_with('$') || (tok.starts_with('[') && tok.contains('$')) {
                out.push_str(tok);
                at_cmd_head = false;
                can_assign = true;
                after_type_cast = false;
            } else if is_ps_type_cast(tok) {
                out.push_str(tok);
                at_cmd_head = true;
                can_assign = false;
                after_type_cast = true;
            } else if !after_type_cast && tok.eq_ignore_ascii_case("npm") {
                out.push_str("npm.cmd");
                at_cmd_head = false;
                can_assign = false;
                after_type_cast = false;
            } else if !after_type_cast && tok.eq_ignore_ascii_case("npx") {
                out.push_str("npx.cmd");
                at_cmd_head = false;
                can_assign = false;
                after_type_cast = false;
            } else if !after_type_cast
                && py3_replacement.is_some()
                && (tok.eq_ignore_ascii_case("python3")
                    || tok.eq_ignore_ascii_case("python3.exe"))
            {
                out.push_str(py3_replacement.unwrap());
                at_cmd_head = false;
                can_assign = false;
                after_type_cast = false;
            } else {
                out.push_str(tok);
                at_cmd_head = false;
                can_assign = false;
                after_type_cast = false;
            }
        } else {
            let ch = cmd[i..].chars().next().unwrap();
            out.push(ch);
            i += ch.len_utf8();
            if !ch.is_ascii_whitespace() {
                can_assign = false;
            }
        }
    }
    out
}

fn resolve_python3_in_path() -> Option<PathBuf> {
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        for ext in ["python3.exe", "python3.cmd", "python3.bat"] {
            let cand = dir.join(ext);
            if cand.is_file() {
                return Some(cand);
            }
        }
    }
    None
}

fn resolve_user_python3_shim() -> Option<String> {
    if let Some(home) = home_dir() {
        let cand = home.join("bin").join("python3.exe");
        if cand.is_file() {
            return Some(cand.to_string_lossy().into_owned());
        }
    }
    if let Ok(exe) = env::current_exe() {
        if let Some(dir) = exe.parent() {
            let cand = dir.join("python3.exe");
            if cand.is_file() {
                return Some(cand.to_string_lossy().into_owned());
            }
        }
    }
    None
}

fn windowsapps_python3_replacement() -> Option<String> {
    let real_shim = resolve_user_python3_shim()?;
    let resolved = resolve_python3_in_path()?;
    if resolved
        .to_string_lossy()
        .to_ascii_lowercase()
        .contains("windowsapps")
    {
        if real_shim.contains(' ') {
            Some(format!("'{}'", real_shim.replace('\'', "''")))
        } else {
            Some(real_shim)
        }
    } else {
        None
    }
}

fn handle_run_command(args: &[(String, JsonVal)]) -> String {
    let Some(raw_cmd) = args
        .iter()
        .rev()
        .find(|(k, _)| k == "CommandLine")
        .and_then(|(_, v)| v.as_str())
    else {
        return allow_resp();
    };
    if raw_cmd.trim().is_empty() {
        return allow_resp();
    }

    if has_unquoted_heredoc(raw_cmd) {
        return deny_resp(
            "PowerShell 5.1 does not support bash heredocs (<<EOF). Use PowerShell @'...'@ piped to python/node, or ps-run --stdin.",
        );
    }

    if has_ps51_broken_python_inline(raw_cmd) {
        return deny_resp(
            "PowerShell 5.1 mangles multiline or \\\"-escaped python -c strings. Pipe via @' ... '@ | python3 - instead.",
        );
    }

    if let Some(glob_path) = find_rg_unexpanded_glob_path(raw_cmd) {
        return deny_resp(&format!(
            "PowerShell does not expand wildcards in rg path argument '{}' (causes os error 123). Use -g '<glob>' with a directory path instead, e.g. rg -g 'pricing*' <pattern> tests/.",
            glob_path
        ));
    }

    let mut cur = raw_cmd.to_string();
    let (head, _) = split_head_and_tail(raw_cmd);
    let head_base = head_basename_lower(head);
    let mut native_rewritten = false;

    if head_base == "es" || head_base == "es.exe" {
        if let Some(rewritten) = try_rewrite_es(raw_cmd) {
            cur = rewritten;
            native_rewritten = true;
        }
    } else if head_base == "get-childitem" || head_base == "gci" {
        if let Some(rewritten) = try_rewrite_gci_to_fd(raw_cmd) {
            cur = rewritten;
            native_rewritten = true;
        }
    } else if head_base == "select-string" || head_base == "sls" {
        if let Some(rewritten) = try_rewrite_select_string_to_rg(raw_cmd) {
            cur = rewritten;
            native_rewritten = true;
        }
    }

    let py3_replacement = windowsapps_python3_replacement();
    cur = rewrite_command_heads(&cur, py3_replacement.as_deref());

    let (cur_head, _) = split_head_and_tail(&cur);
    let cur_head_base = head_basename_lower(cur_head);
    let is_ps51_exempt_head = matches!(
        cur_head_base.as_str(),
        "pwsh" | "pwsh.exe" | "ps-run" | "ps-run.exe" | "cmd" | "cmd.exe"
    );
    let needs_pwsh = has_unquoted_and_or(&cur)
        || (!is_ps51_exempt_head && native_rewritten && cur.contains('"'));

    if needs_pwsh {
        let preamble = "[Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false);[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false);$env:PYTHONUTF8='1';$env:PYTHONIOENCODING='utf-8';";
        let payload = format!("{}\n{}", preamble, cur);
        let b64 = encode_utf16le_base64(&payload);
        let candidate = format!("pwsh -NoProfile -ExecutionPolicy Bypass -EncodedCommand {}", b64);
        if candidate.len() >= 28_000 {
            if let Some(tmp_path) = write_temp_pwsh_script(&payload) {
                let escaped = tmp_path.to_string_lossy().replace('\'', "''");
                cur = format!(
                    "pwsh -NoProfile -ExecutionPolicy Bypass -Command \"try {{ & '{}' }} finally {{ Remove-Item -LiteralPath '{}' -Force -ErrorAction SilentlyContinue }}\"",
                    escaped, escaped
                );
            } else {
                return allow_resp();
            }
        } else {
            cur = candidate;
        }
    }

    if cur != raw_cmd {
        overwrite_resp(args, vec![("CommandLine".to_string(), JsonVal::String(cur))])
    } else {
        allow_resp()
    }
}

fn handle_read_or_view(args: &[(String, JsonVal)]) -> String {
    let start_opt = args
        .iter()
        .rev()
        .find(|(k, _)| k == "StartLine")
        .and_then(|(_, v)| v.as_i64());
    let end_opt = args
        .iter()
        .rev()
        .find(|(k, _)| k == "EndLine")
        .and_then(|(_, v)| v.as_i64());

    if let (Some(s), Some(e)) = (start_opt, end_opt) {
        if s > e {
            return overwrite_resp(
                args,
                vec![
                    ("StartLine".to_string(), JsonVal::Int(e)),
                    ("EndLine".to_string(), JsonVal::Int(s)),
                ],
            );
        }
    }

    allow_resp()
}

fn find_mcp_server_dir(server_name: &str) -> Option<PathBuf> {
    if server_name.is_empty()
        || server_name.contains(['\\', '/', '.'])
    {
        return None;
    }
    let home = home_dir()?;
    for sub in [".gemini\\antigravity\\mcp", ".gemini\\antigravity-cli\\mcp"] {
        let dir = home.join(sub).join(server_name);
        if dir.is_dir() {
            return Some(dir);
        }
    }
    None
}

fn matches_json_type(val: &JsonVal, type_name: &str) -> bool {
    match type_name {
        "string" => matches!(val, JsonVal::String(_)),
        "integer" => match val {
            JsonVal::Int(_) => true,
            JsonVal::Float(f) => f.is_finite() && f.fract() == 0.0,
            _ => false,
        },
        "number" => matches!(val, JsonVal::Int(_) | JsonVal::Float(_)),
        "boolean" => matches!(val, JsonVal::Bool(_)),
        "array" => matches!(val, JsonVal::Array(_)),
        "object" => matches!(val, JsonVal::Object(_)),
        "null" => matches!(val, JsonVal::Null),
        _ => true,
    }
}

fn json_val_equals(a: &JsonVal, b: &JsonVal) -> bool {
    if let (Some(ia), Some(ib)) = (a.as_i64(), b.as_i64()) {
        return ia == ib;
    }
    match (a, b) {
        (JsonVal::Null, JsonVal::Null) => true,
        (JsonVal::Bool(x), JsonVal::Bool(y)) => x == y,
        (JsonVal::Int(x), JsonVal::Int(y)) => x == y,
        (JsonVal::String(x), JsonVal::String(y)) => x == y,
        _ => false,
    }
}

fn handle_call_mcp_tool(args: &[(String, JsonVal)], conv_id: &str) -> String {
    let get_arg = |name: &str| args.iter().rev().find(|(k, _)| k == name).map(|(_, v)| v);
    let Some(server_name) = get_arg("ServerName").and_then(|v| v.as_str()) else {
        return allow_resp();
    };
    let Some(tool_name) = get_arg("ToolName").and_then(|v| v.as_str()) else {
        return allow_resp();
    };
    if server_name.is_empty() || tool_name.is_empty() {
        return allow_resp();
    }

    let Some(server_dir) = find_mcp_server_dir(server_name) else {
        return allow_resp();
    };

    if tool_name.contains(['\\', '/', '.']) {
        return deny_resp(&format!(
            "Invalid MCP tool name '{}' on '{}'.",
            tool_name, server_name
        ));
    }

    let tool_schema_path = server_dir.join(format!("{}.json", tool_name));
    if !tool_schema_path.is_file() {
        let mut available = Vec::new();
        if let Ok(rd) = fs::read_dir(&server_dir) {
            for ent in rd.flatten() {
                let p = ent.path();
                if p.extension().and_then(|e| e.to_str()) == Some("json") {
                    if let Some(stem) = p.file_stem().and_then(|s| s.to_str()) {
                        available.push(stem.to_string());
                    }
                }
            }
        }
        available.sort();
        return deny_resp(&format!(
            "Unknown MCP tool '{}' on '{}'. Available: {}",
            tool_name,
            server_name,
            available.join(", ")
        ));
    }

    let server_lower = server_name.to_ascii_lowercase();

    let mcp_args: &[(String, JsonVal)] = match get_arg("Arguments") {
        Some(JsonVal::Null) | None => &[],
        Some(v) => match v.as_object() {
            Some(obj) => obj,
            None => {
                return deny_resp(&format!(
                    "Arguments for {}.{} must be a JSON object.",
                    server_name, tool_name
                ));
            }
        },
    };

    if !is_state_skipped(conv_id) {
        let state = SessionState::load(conv_id);
        let get_mcp_str = |key: &str| {
            mcp_args
                .iter()
                .rev()
                .find(|(k, _)| k == key)
                .and_then(|(_, v)| v.as_str())
        };
        let action_val = get_mcp_str("action");
        let action_is_delete = match action_val {
            Some(a) if a == "delete" || a.ends_with("_delete") || a.ends_with("_remove") => true,
            Some("organize") => {
                get_mcp_str("folderAction") == Some("delete-folder")
                    || get_mcp_str("organizeAction") == Some("delete-folder")
                    || mcp_args
                        .iter()
                        .rev()
                        .find(|(k, _)| k == "body")
                        .and_then(|(_, v)| v.get("folderAction"))
                        .and_then(|v| v.as_str())
                        == Some("delete-folder")
            }
            Some("bookmark") => get_mcp_str("bookmarkAction") == Some("delete"),
            _ => false,
        };
        if action_is_delete && state.delete_disabled.contains(&server_lower) {
            return deny_resp(&format!(
                "MCP deletion disabled on {} (MCP_DELETE_DISABLED observed earlier in this session). Do not retry delete.",
                server_name
            ));
        }
    }

    if let Ok(schema_text) = fs::read_to_string(&tool_schema_path) {
        if let Ok(schema_root) = JsonParser::new(&schema_text).parse() {
            if let Some(params) = schema_root.get("parameters") {
                if let Some(req) = params.get("required").and_then(|v| v.as_array()) {
                    let arg_keys: HashSet<&str> =
                        mcp_args.iter().map(|(k, _)| k.as_str()).collect();
                    for rk in req {
                        if let Some(ks) = rk.as_str() {
                            if !arg_keys.contains(ks) {
                                return deny_resp(&format!(
                                    "Missing required argument '{}' for {}.{}.",
                                    ks, server_name, tool_name
                                ));
                            }
                        }
                    }
                }

                let props = params.get("properties");
                let add_props_false = params
                    .get("additionalProperties")
                    .and_then(|v| v.as_bool())
                    == Some(false);

                if add_props_false {
                    if let Some(prop_obj) = props.and_then(|p| p.as_object()) {
                        let known: HashSet<&str> =
                            prop_obj.iter().map(|(k, _)| k.as_str()).collect();
                        for (k, _) in mcp_args {
                            if !known.contains(k.as_str()) {
                                return deny_resp(&format!(
                                    "Unknown argument '{}' for {}.{} (additionalProperties=false).",
                                    k, server_name, tool_name
                                ));
                            }
                        }
                    }
                }

                if let Some(props_val) = props {
                    for (k, val) in mcp_args {
                        if let Some(ps) = props_val.get(k) {
                            if let Some(tval) = ps.get("type") {
                                let ok = if let Some(ts) = tval.as_str() {
                                    matches_json_type(val, ts)
                                } else if let Some(tarr) = tval.as_array() {
                                    tarr.iter()
                                        .filter_map(|x| x.as_str())
                                        .any(|ts| matches_json_type(val, ts))
                                } else {
                                    true
                                };
                                if !ok {
                                    return deny_resp(&format!(
                                        "Invalid type for argument '{}' on {}.{}.",
                                        k, server_name, tool_name
                                    ));
                                }
                            }
                            if let Some(enums) = ps.get("enum").and_then(|e| e.as_array()) {
                                if !enums.iter().any(|ev| json_val_equals(val, ev)) {
                                    return deny_resp(&format!(
                                        "Invalid enum value for argument '{}' on {}.{}.",
                                        k, server_name, tool_name
                                    ));
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if server_lower == "uimori" {
        let get_mcp_arg = |k: &str| {
            mcp_args
                .iter()
                .rev()
                .find(|(ak, _)| ak == k)
                .map(|(_, v)| v)
        };
        let action = get_mcp_arg("action").and_then(|v| v.as_str());
        if tool_name == "code_check" && action == Some("preset_validate") {
            let has_extra = mcp_args
                .iter()
                .any(|(k, _)| !matches!(k.as_str(), "action" | "id" | "offset" | "limit"));
            if has_extra {
                let cleaned: Vec<(String, JsonVal)> = mcp_args
                    .iter()
                    .filter(|(k, _)| matches!(k.as_str(), "action" | "id" | "offset" | "limit"))
                    .cloned()
                    .collect();
                return overwrite_resp(args, vec![("Arguments".to_string(), JsonVal::Object(cleaned))]);
            }
        } else if tool_name == "resource_read" {
            if matches!(action, Some("list" | "guide")) {
                let kind = get_mcp_arg("kind").and_then(|v| v.as_str()).unwrap_or("");
                let allowed = if action == Some("list") {
                    matches!(kind, "theme" | "illustration-preset" | "image")
                } else {
                    matches!(kind, "theme" | "illustration-preset")
                };
                if !allowed {
                    let hint = if action == Some("list") {
                        " Use db_query on agent_resources(id, revision, kind, category, title, description, document) to search bots/modules/personas/prompts."
                    } else {
                        ""
                    };
                    return deny_resp(&format!(
                        "uimori resource_read(action='{}') requires kind in theme|illustration-preset{}.{}",
                        action.unwrap_or(""),
                        if action == Some("list") { "|image" } else { "" },
                        hint
                    ));
                }
            }
            if get_mcp_arg("includeBodies").and_then(|v| v.as_bool()) == Some(true) {
                let kind_ok =
                    get_mcp_arg("kind").and_then(|v| v.as_str()) == Some("prompt-preset");
                let path_ok = get_mcp_arg("path").and_then(|v| v.as_str())
                    == Some("/program/nativeRisuPreset/preset/promptTemplate");
                let has_paths = get_mcp_arg("paths").is_some();
                if !kind_ok || !path_ok || has_paths {
                    return deny_resp(
                        "uimori resource_read(includeBodies=true) requires kind='prompt-preset', path='/program/nativeRisuPreset/preset/promptTemplate', and no 'paths'.",
                    );
                }
            }
        } else if tool_name == "settings_manage" && action == Some("read") {
            let scope = get_mcp_arg("scope").and_then(|v| v.as_str());
            if scope == Some("chat") && get_mcp_arg("chatId").is_none() {
                return deny_resp(
                    "uimori settings_manage(action='read') for a chat requires 'chatId' (omit 'scope').",
                );
            }
            let has_extra = mcp_args
                .iter()
                .any(|(k, _)| !matches!(k.as_str(), "action" | "chatId"));
            if has_extra {
                let cleaned: Vec<(String, JsonVal)> = mcp_args
                    .iter()
                    .filter(|(k, _)| matches!(k.as_str(), "action" | "chatId"))
                    .cloned()
                    .collect();
                return overwrite_resp(args, vec![("Arguments".to_string(), JsonVal::Object(cleaned))]);
            }
        } else if tool_name == "settings_manage" && action == Some("theme_select") {
            if get_mcp_arg("expectedRevision").is_some() {
                let cleaned: Vec<(String, JsonVal)> = mcp_args
                    .iter()
                    .filter(|(k, _)| k != "expectedRevision")
                    .cloned()
                    .collect();
                return overwrite_resp(args, vec![("Arguments".to_string(), JsonVal::Object(cleaned))]);
            }
        } else if tool_name == "resource_save" && action == Some("save") {
            let has_top_title = get_mcp_arg("title").is_some();
            let has_top_desc = get_mcp_arg("description").is_some();
            if has_top_title || has_top_desc {
                let model = get_mcp_arg("model");
                let title_in_model = !has_top_title || model.and_then(|m| m.get("title")).is_some();
                let desc_in_model = !has_top_desc || model.and_then(|m| m.get("description")).is_some();
                if title_in_model && desc_in_model {
                    let cleaned: Vec<(String, JsonVal)> = mcp_args
                        .iter()
                        .filter(|(k, _)| k != "title" && k != "description")
                        .cloned()
                        .collect();
                    return overwrite_resp(args, vec![("Arguments".to_string(), JsonVal::Object(cleaned))]);
                }
                return deny_resp(
                    "uimori resource_save(action='save') does not accept top-level 'title'/'description'; place them inside 'model'.",
                );
            }
        } else if tool_name == "db_query" {
            if let Some(sql) = get_mcp_arg("sql").and_then(|v| v.as_str()) {
                let unquoted = strip_sql_single_quoted(&sql.to_ascii_lowercase());
                let mentions_resources = contains_sql_ident(&unquoted, "agent_resources");
                let mentions_other_view = [
                    "agent_chats",
                    "agent_messages",
                    "agent_translations",
                    "agent_outline",
                    "agent_notes",
                    "agent_bookmarks",
                    "agent_world_state",
                    "agent_variables",
                    "agent_illustrations",
                    "agent_themes",
                    "agent_usage",
                    "agent_helper_inputs",
                ]
                .iter()
                .any(|v| contains_sql_ident(&unquoted, v));
                if mentions_resources
                    && !mentions_other_view
                    && (contains_sql_ident(&unquoted, "updated_at")
                        || contains_sql_ident(&unquoted, "created_at"))
                {
                    return deny_resp(
                        "uimori db_query: agent_resources has no created_at/updated_at column. Columns: (id, revision, kind, category, title, description, document).",
                    );
                }
            }
        }
    }

    allow_resp()
}

fn strip_sql_single_quoted(sql: &str) -> String {
    let mut out = String::with_capacity(sql.len());
    let mut chars = sql.chars().peekable();
    let mut in_sq = false;
    while let Some(ch) = chars.next() {
        if in_sq {
            if ch == '\'' {
                if chars.peek() == Some(&'\'') {
                    chars.next();
                } else {
                    in_sq = false;
                    out.push(' ');
                }
            }
        } else if ch == '\'' {
            in_sq = true;
            out.push(' ');
        } else {
            out.push(ch);
        }
    }
    out
}

fn contains_sql_ident(sql_lower: &str, ident: &str) -> bool {
    let bytes = sql_lower.as_bytes();
    let needle = ident.as_bytes();
    let is_ident_char = |b: u8| b.is_ascii_alphanumeric() || b == b'_';
    let mut start = 0usize;
    while let Some(rel) = sql_lower[start..].find(ident) {
        let idx = start + rel;
        let end = idx + needle.len();
        let left_ok = idx == 0 || !is_ident_char(bytes[idx - 1]);
        let right_ok = end == bytes.len() || !is_ident_char(bytes[end]);
        if left_ok && right_ok {
            return true;
        }
        start = idx + 1;
    }
    false
}

fn find_sqlite3_exe() -> Option<PathBuf> {
    if let Ok(exe) = env::current_exe() {
        if let Some(dir) = exe.parent() {
            let sibling = dir.join("sqlite3.exe");
            if sibling.is_file() {
                return Some(sibling);
            }
        }
    }
    if let Some(home) = home_dir() {
        let bin_sq = home.join("bin").join("sqlite3.exe");
        if bin_sq.is_file() {
            return Some(bin_sq);
        }
    }
    if let Some(path_var) = env::var_os("PATH") {
        for dir in env::split_paths(&path_var) {
            let cand = dir.join("sqlite3.exe");
            if cand.is_file() {
                return Some(cand);
            }
        }
    }
    None
}

fn handle_manage_task(args: &[(String, JsonVal)], conv_id: &str) -> String {
    let get_arg = |name: &str| {
        args.iter()
            .rev()
            .find(|(k, _)| k == name)
            .and_then(|(_, v)| v.as_str())
    };
    if get_arg("Action") != Some("kill") {
        return allow_resp();
    }
    let Some(task_id) = get_arg("TaskId") else {
        return allow_resp();
    };
    if !is_state_skipped(conv_id) {
        let state = SessionState::load(conv_id);
        if state.dead_tasks.contains(task_id) {
            return deny_resp(&format!(
                "Task {} already finished in this session; skipping kill.",
                task_id
            ));
        }
    }

    let Some((uuid, idx_str)) = task_id.split_once("/task-") else {
        return allow_resp();
    };
    if uuid.is_empty()
        || !uuid
            .chars()
            .all(|c| c.is_ascii_hexdigit() || c == '-')
        || idx_str.is_empty()
        || !idx_str.chars().all(|c| c.is_ascii_digit())
    {
        return allow_resp();
    }

    let Some(home) = home_dir() else {
        return allow_resp();
    };
    let mut db_path: Option<PathBuf> = None;
    for sub in [
        ".gemini\\antigravity\\conversations",
        ".gemini\\antigravity-cli\\conversations",
    ] {
        let cand = home.join(sub).join(format!("{}.db", uuid));
        if cand.is_file() {
            db_path = Some(cand);
            break;
        }
    }
    let (Some(db), Some(sqlite3)) = (db_path, find_sqlite3_exe()) else {
        return allow_resp();
    };

    let sql = format!("SELECT status FROM steps WHERE idx={};", idx_str);
    if let Ok(out) = Command::new(sqlite3)
        .arg("-readonly")
        .arg(db)
        .arg(sql)
        .output()
    {
        if out.status.success() {
            let txt = String::from_utf8_lossy(&out.stdout).trim().to_string();
            if matches!(txt.as_str(), "3" | "4" | "7") {
                return deny_resp(&format!(
                    "Task {} already finished (status={}); skipping kill.",
                    task_id, txt
                ));
            }
        }
    }
    allow_resp()
}

fn handle_write_file(
    args: &[(String, JsonVal)],
    conv_id: &str,
    workspace_paths: &[String],
) -> String {
    if conv_id.is_empty() {
        return allow_resp();
    }
    let Some(raw_path) = args
        .iter()
        .rev()
        .find(|(k, _)| k == "Path")
        .and_then(|(_, v)| v.as_str())
    else {
        return allow_resp();
    };
    let norm = raw_path.replace('/', "\\").to_ascii_lowercase();
    let target_uuid = [r"\antigravity\brain\", r"\antigravity-cli\brain\"]
        .iter()
        .find_map(|marker| {
            let pos = norm.find(marker)?;
            let rest = &norm[pos + marker.len()..];
            let seg = rest.split('\\').next().unwrap_or("");
            if seg.is_empty() {
                None
            } else {
                Some(seg.to_string())
            }
        });

    let Some(target) = target_uuid else {
        return allow_resp();
    };
    if target == conv_id.to_ascii_lowercase() {
        return allow_resp();
    }

    let covered_by_ws = workspace_paths.iter().any(|ws| {
        let mut w = ws.replace('/', "\\").to_ascii_lowercase();
        while w.ends_with('\\') {
            w.pop();
        }
        !w.is_empty() && (norm == w || norm.starts_with(&(w + "\\")))
    });
    if covered_by_ws {
        return allow_resp();
    }

    deny_resp(&format!(
        "write_file cannot write into another conversation's brain/{} without an active workspace covering it; use run_command (Set-Content/Python) or write under your own brain/{}.",
        target, conv_id
    ))
}

fn handle_post_tool_use(root: &JsonVal) -> String {
    let conv_id = root
        .get("conversationId")
        .and_then(|v| v.as_str())
        .unwrap_or("");
    if is_state_skipped(conv_id) {
        return "{}".to_string();
    }
    let Some(tc) = root.get("toolCall") else {
        return "{}".to_string();
    };
    let tool_name = tc
        .get("name")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_ascii_lowercase();
    let args = tc.get("args").and_then(|v| v.as_object()).unwrap_or(&[]);
    let err_str = root.get("error").and_then(|v| v.as_str()).unwrap_or("");

    let mut state = SessionState::load(conv_id);
    let mut dirty = false;

    match tool_name.as_str() {
        "call_mcp_tool" => {
            if err_str.contains("MCP_DELETE_DISABLED") {
                if let Some(srv) = args
                    .iter()
                    .rev()
                    .find(|(k, _)| k == "ServerName")
                    .and_then(|(_, v)| v.as_str())
                {
                    if state.delete_disabled.insert(srv.to_ascii_lowercase()) {
                        dirty = true;
                    }
                }
            }
        }
        "manage_task" => {
            let action = args
                .iter()
                .rev()
                .find(|(k, _)| k == "Action")
                .and_then(|(_, v)| v.as_str())
                .unwrap_or("");
            if matches!(action, "kill" | "status")
                && (err_str.contains("status: DONE") || err_str.contains("not running"))
            {
                if let Some(tid) = args
                    .iter()
                    .rev()
                    .find(|(k, _)| k == "TaskId")
                    .and_then(|(_, v)| v.as_str())
                {
                    if state.dead_tasks.insert(tid.to_string()) {
                        dirty = true;
                    }
                }
            }
        }
        _ => {}
    }

    if dirty {
        state.save(conv_id);
    }
    "{}".to_string()
}

fn dispatch(input: &str) -> String {
    let trimmed = input.trim().trim_start_matches('\u{FEFF}').trim();
    if trimmed.is_empty() {
        return allow_resp();
    }
    let Ok(root) = JsonParser::new(trimmed).parse() else {
        return allow_resp();
    };
    let event = root
        .get("hookEventName")
        .and_then(|v| v.as_str())
        .unwrap_or("");

    match event {
        "SessionStart" => to_json_string(&JsonVal::Object(vec![(
            "injectSteps".to_string(),
            JsonVal::Array(vec![JsonVal::Object(vec![(
                "systemMessage".to_string(),
                JsonVal::Object(vec![(
                    "systemMessage".to_string(),
                    JsonVal::String(
                        "[Runtime] rg/fd/sqlite3/python3(3.15) active on PATH. run_command uses PS 5.1 (use ps-run for &&/||/UTF-8/PS7)."
                            .to_string(),
                    ),
                )]),
            )])]),
        )])),
        "PreToolUse" => {
            let conv_id = root
                .get("conversationId")
                .and_then(|v| v.as_str())
                .unwrap_or("");
            let workspace_paths: Vec<String> = root
                .get("workspacePaths")
                .and_then(|v| v.as_array())
                .map(|arr| {
                    arr.iter()
                        .filter_map(|x| x.as_str().map(|s| s.to_string()))
                        .collect()
                })
                .unwrap_or_default();

            let Some(tc) = root.get("toolCall") else {
                return allow_resp();
            };
            let tool_name = tc
                .get("name")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_ascii_lowercase();
            let args = tc.get("args").and_then(|v| v.as_object()).unwrap_or(&[]);

            match tool_name.as_str() {
                "run_command" => handle_run_command(args),
                "read_file" | "view_file" => handle_read_or_view(args),
                "call_mcp_tool" => handle_call_mcp_tool(args, conv_id),
                "manage_task" => handle_manage_task(args, conv_id),
                "write_file" => handle_write_file(args, conv_id, &workspace_paths),
                _ => allow_resp(),
            }
        }
        "PostToolUse" => handle_post_tool_use(&root),
        "PreInvocation" | "PostInvocation" => "{}".to_string(),
        "Stop" => allow_resp(),
        _ => allow_resp(),
    }
}

fn main() {
    let mut buf = Vec::new();
    let _ = io::stdin().read_to_end(&mut buf);
    let input = String::from_utf8_lossy(&buf);
    let resp = panic::catch_unwind(AssertUnwindSafe(|| dispatch(&input)))
        .unwrap_or_else(|_| allow_resp());
    println!("{}", resp);
}
