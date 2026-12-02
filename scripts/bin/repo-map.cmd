@echo off
if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0repo-map.py" %*
) else (
  python "%~dp0repo-map.py" %*
)
exit /b %ERRORLEVEL%
