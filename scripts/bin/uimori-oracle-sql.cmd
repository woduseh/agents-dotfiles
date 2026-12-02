@echo off
if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0uimori-oracle-sql.py" %*
) else (
  python "%~dp0uimori-oracle-sql.py" %*
)
exit /b %ERRORLEVEL%
