@echo off
setlocal DisableDelayedExpansion
if not defined VSSCRIPT_PATH if exist "%~dp0VSScript.dll" set "VSSCRIPT_PATH=%~dp0VSScript.dll"
"%~dp0mpv.exe" --player-operation-mode=pseudo-gui %*
exit /b %ERRORLEVEL%
