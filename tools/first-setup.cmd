@echo off
setlocal DisableDelayedExpansion
set "SCRIPT=%~dp0portable_config\tools\first-setup.ps1"
set "WINDOW=%~dp0portable_config\tools\first-setup-ui.ps1"
set "POWERSHELL=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"

if not exist "%SCRIPT%" (
    >&2 echo MPV Setup: Please extract the entire ZIP before running first-setup.cmd.
    if "%~1"=="" pause
    exit /b 2
)
if not "%~1"=="" goto console
if not exist "%WINDOW%" goto console

start "" /min "%POWERSHELL%" -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File "%WINDOW%"
if not errorlevel 1 exit /b 0

:console
"%POWERSHELL%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %*
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
