
@echo off
setlocal

set "SCRIPT=%~dp0usb_remote_action.ps1"

if not exist "%SCRIPT%" (
    exit /b 1
)

powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT%"

exit /b %ERRORLEVEL%
