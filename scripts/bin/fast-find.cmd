@echo off
if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0fast-find.py" %*
) else (
  python "%~dp0fast-find.py" %*
)
exit /b %ERRORLEVEL%
