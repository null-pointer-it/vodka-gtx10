@echo off
setlocal
rem Reset interpolation on fast camera turns. Keep the original frame and HUD.
set "LARP_FRAME_GENERATOR=mvfg"
set "LARP_FRAME_GENERATION=2x"
set "LARP_FG_TURN_RESET=5"
call "%~dp0GRAPPA-Profile.cmd" geometry2 play indirect
