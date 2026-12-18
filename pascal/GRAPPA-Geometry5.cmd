@echo off
setlocal
set "GRAPPA_GEOMETRY_V5=1"
set "GRAPPA_MVFG23=1"
call "%~dp0GRAPPA-Geometry4.cmd" "%~1"
exit /b %errorlevel%
