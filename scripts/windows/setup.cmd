@echo off
rem Run setup.ps1, the execution policy of Windows is skipped only for this one run and stays as it is
rem The window stays open at the end, so the output can be read after a double click
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
set code=%errorlevel%
pause
exit /b %code%
