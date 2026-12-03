@echo off
rem Run run.ps1, the execution policy of Windows is skipped only for this one run and stays as it is
rem After an error the window stays open, so the message can be read after a double click
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
set code=%errorlevel%
if not %code%==0 pause
exit /b %code%
