## Windows runtime

- **PowerShell & CLI**: Prefer PowerShell 7.7+ (`pwsh`) and `rg`, `fd`, `sqlite3`, `ps-run` in `~/bin/`. Under raw Windows PowerShell 5.1, use `$LASTEXITCODE` instead of `&&`/`||` and call `npm.cmd`/`npx.cmd`. Use absolute paths with .NET file APIs because the process directory can differ from `$PWD`.
- **Piping & CRLF**: Pipe complex PowerShell via `@' ... '@ | ps-run --stdin` and escaped or multiline Python via `@' ... '@ | python3 -` (never `\"` inside PowerShell double quotes). Pass `newline=''` on Python text reads and writes to prevent CRLF churn on LF repos.
- **NTFS worktrees**: Never junction `node_modules` into a worktree—`git worktree remove --force` deletes the main checkout's copy.
