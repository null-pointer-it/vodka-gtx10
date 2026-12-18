@echo off
setlocal
set "GRAPPA_GEOMETRY_V4=1"
call "%~dp0GRAPPA-MVFG22.cmd" "%~1"
exit /b %errorlevel%
