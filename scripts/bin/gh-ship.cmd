@echo off
if exist "%~dp0python3.exe" (
  "%~dp0python3.exe" "%~dp0gh-ship.py" %*
) else (
  python "%~dp0gh-ship.py" %*
)
exit /b %ERRORLEVEL%
