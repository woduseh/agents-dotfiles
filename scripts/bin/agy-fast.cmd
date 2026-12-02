@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0agy-fast-impl.ps1" %*
exit /b %ERRORLEVEL%
