@echo off
setlocal
rem Test one fewer translator on the 6-core i7-8700K. Keep storage scheduling unchanged.
set "LARP_THIN_THREADS=5"
set "LARP_FRAME_GENERATION=off"
call "%~dp0GRAPPA-Profile.cmd" geometry2 play indirect
