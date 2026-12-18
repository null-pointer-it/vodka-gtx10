@echo off
setlocal
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0GRAPPA-Launcher.ps1"
if errorlevel 1 pause
