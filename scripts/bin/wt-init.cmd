@echo off
if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0wt-init.py" %*
) else (
  python "%~dp0wt-init.py" %*
)
exit /b %ERRORLEVEL%
