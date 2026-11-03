@echo off
rem Double-click this file to start the CocoPulse Analytics web app.
rem Options are passed through, for example:  "Open CocoPulse Web App.cmd" -Lan
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\open-web-app.ps1" %*
if errorlevel 1 (
    echo.
    echo The launcher stopped with an error. Read the message above.
    pause
)
endlocal
