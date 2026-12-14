## Windows runtime

- **PowerShell**: Prefer PowerShell 7.7+ (`pwsh`). For Windows PowerShell 5.1 compatibility, use `$LASTEXITCODE` instead of `&&` or `||` and call `npm.cmd` / `npx.cmd`. Use absolute paths with .NET file APIs because the process directory can differ from `$PWD`.
- **Shell piping & CRLF**: Prefer `rg`, `fd`, `sqlite3`, and `ps-run` in `~/bin/` over `Get-ChildItem -Recurse` or `Select-String`. Pipe complex PowerShell via `@' ... '@ | ps-run --stdin`, pipe multiline or escaped Python via `@' ... '@ | python3 -` (never `\"` inside PowerShell double quotes), and pass `newline=''` on Python text reads and writes to prevent CRLF churn on LF repos.
- **NTFS worktrees**: Never junction `node_modules` into a worktree—`git worktree remove --force` deletes the main checkout's copy.
