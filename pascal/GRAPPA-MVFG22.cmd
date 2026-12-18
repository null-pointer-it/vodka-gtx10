@echo off
setlocal
set "GRAPPA_MVFG2=1"
set "GRAPPA_MVFG21=1"
set "GRAPPA_MVFG22=1"
set "LARP_FRAME_GENERATOR=mvfg"
set "LARP_FRAME_GENERATION=2x"
if /i "%~1"=="base" set "LARP_FRAME_GENERATION=off"
set "LARP_FG_TURN_RESET=24"
call "%~dp0GRAPPA-Profile.cmd" geometry2 play indirect
