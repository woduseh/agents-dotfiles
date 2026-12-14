#!/usr/bin/env python3
"""uimori-oracle-sql: Zero-quoting strictly read-only SQLite inspector for Uimori Oracle production DB."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_REPO_CANDIDATES = (
    Path.home() / "ai-workspace" / "uimori",
    Path.home() / "workspace" / "uimori",
)
DEFAULT_CONFIG = ".local/oracle-release.json"
READ_ONLY_START = re.compile(r"^(?:SELECT|WITH|EXPLAIN|PRAGMA)\b", re.IGNORECASE)
PRAGMA_ASSIGN = re.compile(r"^PRAGMA\s+(?:[A-Za-z0-9_]+\.)?[A-Za-z0-9_]+\s*=", re.IGNORECASE)
PRAGMA_CALL = re.compile(r"^PRAGMA\s+(?:[A-Za-z0-9_]+\.)?([A-Za-z0-9_]+)\s*\(", re.IGNORECASE)
READ_ONLY_PRAGMA_FUNCS = frozenset({
    "table_info",
    "table_xinfo",
    "table_list",
    "index_list",
    "index_info",
    "index_xinfo",
    "foreign_key_list",
    "database_list",
    "collation_list",
    "function_list",
    "module_list",
    "pragma_list",
    "compile_options",
    "integrity_check",
    "quick_check",
    "foreign_key_check",
})


def _configure_stdio() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _strip_leading_sql_comments(sql: str) -> str:
    text = sql.lstrip("\ufeff \t\r\n")
    while True:
        if text.startswith("--"):
            nl = text.find("\n")
            text = "" if nl == -1 else text[nl + 1 :].lstrip("\ufeff \t\r\n")
        elif text.startswith("/*"):
            end = text.find("*/")
            if end == -1:
                break
            text = text[end + 2 :].lstrip("\ufeff \t\r\n")
        else:
            break
    return text


def _split_sql_statements(sql: str) -> list[str]:
    text = sql.lstrip("\ufeff")
    statements: list[str] = []
    buf: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "-" and nxt == "-":
            end = text.find("\n", i + 2)
            if end == -1:
                buf.append(text[i:])
                break
            buf.append(text[i : end + 1])
            i = end + 1
            continue
        if ch == "/" and nxt == "*":
            end = text.find("*/", i + 2)
            if end == -1:
                buf.append(text[i:])
                break
            buf.append(text[i : end + 2])
            i = end + 2
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            start = i
            i += 1
            while i < n:
                if text[i] == quote:
                    if i + 1 < n and text[i + 1] == quote:
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            buf.append(text[start:i])
            continue
        if ch == "[":
            end = text.find("]", i + 1)
            if end == -1:
                buf.append(text[i:])
                break
            buf.append(text[i : end + 1])
            i = end + 1
            continue
        if ch == ";":
            chunk = "".join(buf).strip()
            if _strip_leading_sql_comments(chunk):
                statements.append(chunk)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if _strip_leading_sql_comments(tail):
        statements.append(tail)
    return statements


def _assert_read_only(sql: str) -> None:
    cleaned = _strip_leading_sql_comments(sql)
    if not cleaned or not READ_ONLY_START.match(cleaned) or PRAGMA_ASSIGN.match(cleaned):
        raise SystemExit("uimori-oracle-sql: only read-only SELECT/WITH/EXPLAIN/read-PRAGMA queries are allowed.")
    call_match = PRAGMA_CALL.match(cleaned)
    if call_match and call_match.group(1).lower() not in READ_ONLY_PRAGMA_FUNCS:
        raise SystemExit(
            f"uimori-oracle-sql: PRAGMA {call_match.group(1)}(...) is not on the read-only allowlist."
        )


def _parse_read_only_statements(sql: str) -> list[str]:
    statements = _split_sql_statements(sql)
    if not statements:
        raise SystemExit("uimori-oracle-sql: only read-only SELECT/WITH/EXPLAIN/read-PRAGMA queries are allowed.")
    for stmt in statements:
        _assert_read_only(stmt)
    return statements


def _resolve_ssh() -> str:
    if os.name == "nt":
        candidate = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh.exe"
        if candidate.is_file():
            return str(candidate)
    return shutil.which("ssh") or "ssh"


def _find_local_container() -> tuple[list[str], str] | None:
    candidates: list[list[str]] = []
    docker = shutil.which("docker")
    if docker:
        candidates.append([docker])
        sudo = shutil.which("sudo")
        if sudo:
            candidates.append([sudo, "-n", docker])
    for cmd in candidates:
        proc = subprocess.run(
            [*cmd, "ps", "--filter", "label=io.uimori.managed=true", "--filter", "status=running", "-q"],
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
        )
        if proc.returncode == 0:
            lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            if lines:
                return cmd, lines[0]
    return None


def _default_repo_dir() -> Path:
    for candidate in DEFAULT_REPO_CANDIDATES:
        if candidate.is_dir():
            return candidate
    return DEFAULT_REPO_CANDIDATES[0]


def _build_node_script(mode: str, statements: list[str], schema_filter: str = "") -> str:
    payload_b64 = base64.b64encode(json.dumps(statements, ensure_ascii=False).encode("utf-8")).decode("ascii")
    schema_b64 = base64.b64encode(schema_filter.encode("utf-8")).decode("ascii")
    return f"""
const fs = require('node:fs');
const path = require('node:path');
const {{ DatabaseSync }} = require('node:sqlite');
const db = new DatabaseSync('/data/uimori.sqlite', {{ readOnly: true }});
try {{
  db.exec('PRAGMA query_only=ON; PRAGMA busy_timeout=2000;');
  const mode = {json.dumps(mode)};
  if (mode === 'overview') {{
    const scalar = (q) => Number(Object.values(db.prepare(q).get() ?? {{}})[0] ?? 0);
    const hasTable = (name) =>
      Boolean(db.prepare("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?").get(name));
    const countTable = (name, where = '') =>
      hasTable(name) ? scalar(`SELECT COUNT(*) FROM ${{name}}${{where ? ' WHERE ' + where : ''}}`) : 0;
    const safeFileSize = (target) => {{
      try {{
        const st = fs.lstatSync(target);
        return st.isFile() ? st.size : 0;
      }} catch {{
        return 0;
      }}
    }};
    const walkDir = (dir, maxDepth = 4) => {{
      let files = 0;
      let bytes = 0;
      const visit = (current, depth) => {{
        if (depth > maxDepth) return;
        let entries;
        try {{
          entries = fs.readdirSync(current, {{ withFileTypes: true }});
        }} catch {{
          return;
        }}
        for (const entry of entries) {{
          const full = path.join(current, entry.name);
          let st;
          try {{
            st = fs.lstatSync(full);
          }} catch {{
            continue;
          }}
          if (st.isSymbolicLink()) continue;
          if (st.isDirectory()) visit(full, depth + 1);
          else if (st.isFile()) {{
            files++;
            bytes += st.size;
          }}
        }}
      }};
      visit(dir, 0);
      return {{ files, bytes }};
    }};
    const scanPresentationCache = (dir) => {{
      let files = 0;
      let bytes = 0;
      const byPrefix = {{}};
      try {{
        for (const entry of fs.readdirSync(dir, {{ withFileTypes: true }})) {{
          const full = path.join(dir, entry.name);
          let st;
          try {{
            st = fs.lstatSync(full);
          }} catch {{
            continue;
          }}
          if (!st.isFile()) continue;
          files++;
          bytes += st.size;
          const m = /^(v\\d+-)/.exec(entry.name);
          const prefix = m ? m[1] : entry.name.endsWith('.tmp') ? 'tmp' : 'other';
          const bucket = byPrefix[prefix] ?? {{ files: 0, bytes: 0 }};
          bucket.files++;
          bucket.bytes += st.size;
          byPrefix[prefix] = bucket;
        }}
      }} catch {{}}
      return {{ files, bytes, byPrefix }};
    }};
    const scanCodex = (dir) => {{
      let totalBytes = 0;
      const topEntries = {{}};
      try {{
        for (const entry of fs.readdirSync(dir, {{ withFileTypes: true }})) {{
          const full = path.join(dir, entry.name);
          let st;
          try {{
            st = fs.lstatSync(full);
          }} catch {{
            continue;
          }}
          if (st.isSymbolicLink()) continue;
          if (st.isDirectory()) {{
            const sub = walkDir(full, 4);
            totalBytes += sub.bytes;
            topEntries[entry.name] = sub;
          }} else if (st.isFile()) {{
            totalBytes += st.size;
            topEntries[entry.name] = {{ files: 1, bytes: st.size }};
          }}
        }}
      }} catch {{}}
      return {{ totalBytes, topEntries }};
    }};
    const pageCount = scalar('PRAGMA page_count');
    const pageSize = scalar('PRAGMA page_size');
    const freelistCount = scalar('PRAGMA freelist_count');
    const schemaVersion = scalar('PRAGMA user_version');
    const overview = {{
      schemaVersion,
      dbBytes: pageCount * pageSize,
      freeBytes: freelistCount * pageSize,
      pageCount,
      freelistCount,
      counts: {{
        chats: countTable('chats'),
        sources: countTable('sources'),
        runs: countTable('runs'),
        jobs: countTable('jobs'),
        illustrations: countTable('illustration_jobs'),
        helperTasks: countTable('helper_tasks'),
        variableChats: countTable('chat_variable_states'),
        authorNotes: countTable('chat_author_notes'),
        storyGuides: countTable('chat_story_guides'),
        accessSessions: countTable('access_sessions'),
        events: countTable('events'),
        searchDirty: countTable('search_dirty_sources'),
        illustrationResearchBlobs: countTable(
          'app_metadata',
          "key >= 'illustration-research:' AND key < 'illustration-research;'"
        ),
      }},
      activeWork: {{
        runs: countTable('runs', "status IN ('queued','running')"),
        jobs: countTable('jobs', "status IN ('queued','running')"),
        illustrations: countTable('illustration_jobs', "status IN ('queued','running')"),
        helperTasks: countTable('helper_tasks', "status IN ('queued','running')"),
      }},
      storage: {{
        walBytes: safeFileSize('/data/uimori.sqlite-wal'),
        blobs: walkDir('/data/uimori.sqlite.blobs', 4),
        presentationCache: scanPresentationCache('/data/uimori.sqlite.presentation-cache'),
        codex: scanCodex('/data/uimori.sqlite.codex'),
      }},
    }};
    process.stdout.write(JSON.stringify(overview, null, 2) + '\\n');
  }} else if (mode === 'schema') {{
    const filterRaw = Buffer.from('{schema_b64}', 'base64').toString('utf8').trim();
    const allTables = db
      .prepare("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
      .all();
    const requested =
      filterRaw && filterRaw !== '*'
        ? filterRaw.split(',').map((s) => s.trim()).filter(Boolean)
        : null;
    const requestedLower = requested ? new Set(requested.map((s) => s.toLowerCase())) : null;
    const matched = requestedLower
      ? allTables.filter((t) => requestedLower.has(String(t.name).toLowerCase()))
      : allTables;
    const matchedLower = new Set(matched.map((t) => String(t.name).toLowerCase()));
    const tables = {{}};
    for (const table of matched) {{
      const name = String(table.name);
      const quoted = name.replaceAll('"', '""');
      const columns = db.prepare(`PRAGMA table_info("${{quoted}}")`).all().map((c) => ({{
        name: c.name,
        type: c.type,
        notnull: Boolean(c.notnull),
        pk: Boolean(c.pk),
        dflt: c.dflt_value,
      }}));
      const indexes = db.prepare(`PRAGMA index_list("${{quoted}}")`).all().map((idx) => idx.name);
      const entry = {{ columns, indexes }};
      if (requested) {{
        entry.sql = table.sql;
        entry.indexSql = db
          .prepare("SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name=? AND sql IS NOT NULL ORDER BY name")
          .all(name);
      }}
      tables[name] = entry;
    }}
    const output = requested
      ? {{
          tables,
          missing: requested.filter((r) => !matchedLower.has(r.toLowerCase())),
        }}
      : {{ tableCount: matched.length, tables }};
    process.stdout.write(JSON.stringify(output, null, 2) + '\\n');
  }} else {{
    const statements = JSON.parse(Buffer.from('{payload_b64}', 'base64').toString('utf8'));
    const formatSqlErrorHint = (statement, err) => {{
      const msg = String(err && err.message ? err.message : err);
      const lines = [`uimori-oracle-sql: SQL error: ${{msg}}`];
      const noTable = /no such table:\\s*([^\\s;]+)/i.exec(msg);
      if (noTable) {{
        const missing = noTable[1].replace(/^["'`\\[]|["'`\\]]$/g, '');
        const allTables = db
          .prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
          .all()
          .map((r) => String(r.name));
        const lower = missing.toLowerCase();
        const similar = allTables.filter((t) => t.toLowerCase().includes(lower) || lower.includes(t.toLowerCase()));
        if (['contents', 'content', 'resources', 'resource', 'bots', 'bot', 'themes', 'presets'].includes(lower)) {{
          lines.push('Hint: bots/personas/modules/themes/presets live in table `versions` (columns: kind, subkind, id, revision, title, body, summary_json).');
        }}
        if (similar.length) {{
          lines.push(`Similar tables: ${{similar.slice(0, 12).join(', ')}}`);
        }} else {{
          lines.push(`Use \\`uimori-oracle-sql --schema\\` (${{allTables.length}} tables; core: versions, chats, sources, runs, jobs, attempts, events, provider_batches, illustration_jobs, helper_tasks, image_blobs).`);
        }}
      }}
      const noCol = /no such column:\\s*([^\\s;]+)/i.exec(msg);
      if (noCol) {{
        const referenced = new Set();
        for (const m of statement.matchAll(/\\b(?:FROM|JOIN)\\s+["'`\\[]?([A-Za-z_][A-Za-z0-9_]*)["'`\\]]?/gi)) {{
          referenced.add(m[1]);
        }}
        const allTables = new Map(
          db
            .prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            .all()
            .map((r) => [String(r.name).toLowerCase(), String(r.name)])
        );
        for (const ref of referenced) {{
          const actual = allTables.get(ref.toLowerCase());
          if (!actual) continue;
          const quoted = actual.replaceAll('"', '""');
          const cols = db.prepare(`PRAGMA table_info("${{quoted}}")`).all().map((c) => c.name);
          lines.push(`Columns of ${{actual}}: ${{cols.join(', ')}}`);
        }}
      }}
      return lines.join('\\n') + '\\n';
    }};
    const runStatement = (statement) => {{
      try {{
        return db.prepare(statement).all();
      }} catch (err) {{
        process.stderr.write(formatSqlErrorHint(statement, err));
        process.exitCode = 1;
        return null;
      }}
    }};
    if (statements.length === 1) {{
      const rows = runStatement(statements[0]);
      if (rows !== null) process.stdout.write(JSON.stringify(rows, null, 2) + '\\n');
    }} else {{
      const results = [];
      for (let index = 0; index < statements.length; index++) {{
        const statement = statements[index];
        const rows = runStatement(statement);
        if (rows === null) break;
        results.push({{ index, statement, rows }});
      }}
      if (process.exitCode !== 1) {{
        process.stdout.write(JSON.stringify(results, null, 2) + '\\n');
      }}
    }}
  }}
}} finally {{
  db.close();
}}
"""


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(
        prog="uimori-oracle-sql",
        description="Run strictly read-only SQL queries against the live Uimori Oracle SQLite database.",
    )
    parser.add_argument("sql", nargs="?", default="", help="Read-only SQL query (or semicolon-separated queries) to run.")
    parser.add_argument("--overview", action="store_true", help="Print DB size, schema, row counts, and active work.")
    parser.add_argument(
        "--schema",
        nargs="?",
        const="*",
        default=None,
        help="Print table schemas (all tables when omitted, or comma-separated table names like jobs,attempts).",
    )
    parser.add_argument("--file", default="", help="Read SQL query (or semicolon-separated queries) from a UTF-8 file.")
    parser.add_argument("--stdin", action="store_true", help="Read SQL query from stdin.")
    parser.add_argument(
        "--target",
        choices=["auto", "local", "ssh"],
        default="auto",
        help="Execution target: auto (local Docker on host when running, else SSH), local, or ssh.",
    )
    parser.add_argument("--repo", default="", help="Uimori repository directory for SSH mode (auto-detects ~/ai-workspace/uimori or ~/workspace/uimori).")
    parser.add_argument("--config", default="", help=f"Oracle release config path relative to repo for SSH mode (default: {DEFAULT_CONFIG}).")
    args = parser.parse_args(argv)

    statements: list[str] = []
    schema_filter = ""
    if args.overview:
        mode = "overview"
    elif args.schema is not None:
        mode = "schema"
        schema_filter = str(args.schema)
    else:
        if args.file:
            sql_file = Path(args.file).resolve()
            if not sql_file.is_file():
                sys.stderr.write(f"uimori-oracle-sql: SQL file not found: {sql_file}\n")
                return 2
            sql = sql_file.read_text(encoding="utf-8-sig")
        else:
            sql = sys.stdin.read() if args.stdin else args.sql
        if not sql.lstrip("\ufeff").strip():
            parser.error("Provide a SQL query, --stdin, --file, --schema, or --overview.")
        statements = _parse_read_only_statements(sql)
        mode = "query"

    node_script = _build_node_script(mode, statements, schema_filter)

    use_local = args.target == "local" or (
        args.target == "auto" and os.name != "nt" and not args.repo and not args.config
    )
    if use_local:
        local = _find_local_container()
        if local is not None:
            docker_cmd, cid = local
            exec_cmd = [*docker_cmd, "exec", "-i", cid, "node", "-"]
            proc = subprocess.run(
                exec_cmd,
                input=node_script,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
            )
            if proc.stdout:
                sys.stdout.write(proc.stdout)
            if proc.stderr:
                sys.stderr.write(proc.stderr)
            return proc.returncode
        if args.target == "local":
            sys.stderr.write("uimori-oracle-sql: no running local container with label io.uimori.managed=true found.\n")
            return 2

    repo_dir = Path(args.repo).resolve() if args.repo else _default_repo_dir().resolve()
    cfg_rel = args.config or DEFAULT_CONFIG
    cfg_path = (repo_dir / cfg_rel).resolve()
    if not cfg_path.is_file():
        sys.stderr.write("uimori-oracle-sql: Oracle release config file not found.\n")
        return 2

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    host = str(cfg["host"])
    identity = str((repo_dir / cfg["identityFile"]).resolve())
    known_hosts = str((repo_dir / cfg["knownHostsFile"]).resolve())

    ssh_cmd = [
        _resolve_ssh(),
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=15",
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        f"UserKnownHostsFile={known_hosts}",
        "-i",
        identity,
        host,
        'cid=$(sudo -n docker ps --filter label=io.uimori.managed=true --filter status=running -q | head -n 1); '
        '[ -n "$cid" ] || { echo NO_RUNNING_CONTAINER >&2; exit 2; }; '
        'sudo -n docker exec -i "$cid" node -',
    ]

    proc = subprocess.run(
        ssh_cmd,
        input=node_script,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
