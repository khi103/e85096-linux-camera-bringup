@echo off
setlocal
if not exist "%~dp0Start-E850-UART.ps1" (
  echo [ERROR] Start-E850-UART.ps1 is missing from C:\E850-UART.
  pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-E850-UART.ps1" %*
set "E850_EXIT=%ERRORLEVEL%"
if not "%E850_EXIT%"=="0" (
  echo.
  echo [ERROR] E850 UART stopped. No board flash commands were run.
  pause
)
endlocal & exit /b %E850_EXIT%
