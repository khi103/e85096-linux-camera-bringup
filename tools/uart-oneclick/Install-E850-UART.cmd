@echo off
setlocal
cd /d "%~dp0"
title E850 UART Setup (one time)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-E850-UART.ps1"
if errorlevel 1 (
  echo.
  echo [FAILED] Setup stopped. See the error above.
  pause
  exit /b 1
)
echo.
echo Installation complete. Open a NEW Administrator PowerShell and enter: e850
echo If not found, run: ^& "C:\E850-UART\e850.cmd"
pause
endlocal
