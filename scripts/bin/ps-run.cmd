@echo off
if exist "%~dp0ps-run.exe" (
  "%~dp0ps-run.exe" %*
) else if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0ps-run.py" %*
) else (
  python "%~dp0ps-run.py" %*
)
exit /b %ERRORLEVEL%