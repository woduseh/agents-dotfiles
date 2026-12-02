@echo off
if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0fast-search.py" %*
) else (
  python "%~dp0fast-search.py" %*
)
exit /b %ERRORLEVEL%
