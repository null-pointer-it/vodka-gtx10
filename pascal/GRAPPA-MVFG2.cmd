@echo off
setlocal
set "GRAPPA_MVFG2=1"
set "LARP_FRAME_GENERATOR=mvfg"
set "LARP_FRAME_GENERATION=2x"
if /i "%~1"=="base" set "LARP_FRAME_GENERATION=off"
rem Retain hard resets for abrupt camera cuts. Ordinary turns use motion confidence.
set "LARP_FG_TURN_RESET=24"
call "%~dp0GRAPPA-Profile.cmd" geometry2 play indirect
