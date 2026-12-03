@echo off
setlocal DisableDelayedExpansion
if exist "%~dp0mpv.exe" goto launch
echo [mpv] Cannot find mpv.exe. Extract the full MPV ZIP to a folder and try again. 1>&2
if [%1]==[] pause
exit /b 2

:launch
if not defined VSSCRIPT_PATH if exist "%~dp0VSScript.dll" set "VSSCRIPT_PATH=%~dp0VSScript.dll"
if not [%1]==[] goto with_arguments
start "" "%~dp0mpv.exe" --player-operation-mode=pseudo-gui
if not errorlevel 1 exit /b 0
echo [mpv] Windows could not start mpv.exe. 1>&2
pause
exit /b 1

:with_arguments
"%~dp0mpv.exe" --player-operation-mode=pseudo-gui %*
exit /b %ERRORLEVEL%
