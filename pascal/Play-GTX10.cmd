@echo off
setlocal
title VODKA - GTX 10 (Pascal) profile
rem VODKA on GTX 10 (Pascal) cards: the GTX10 pack's settings for VODKA.
rem Put this file beside vodka.exe, together with the mesh shader patch: d3d12.dll and the meshemu\ folder
rem (third-party\meshemu, built by scripts\build-meshemu.ps1), and meshemu-corner-maj.ps1.
rem First start asks for the game folder and keeps it in config-gtx10.cmd (delete it to be asked again).
rem Arguments: "precompile" compiles the pipelines earlier runs saw, then exits; "dred" logs GPU crashes in detail
rem (about 25 %% slower).
set "VODKA_ROOT=%~dp0"
if "%VODKA_ROOT:~-1%"=="\" set "VODKA_ROOT=%VODKA_ROOT:~0,-1%"
if not exist "%VODKA_ROOT%\config-gtx10.cmd" call :setup || exit /b 1
call "%VODKA_ROOT%\config-gtx10.cmd"
set "LARP_GAME_EXE=%GTX10_GAME%\game_scarlett_master.exe"
if not exist "%LARP_GAME_EXE%" ( echo Game not found: "%LARP_GAME_EXE%". Delete config-gtx10.cmd and start again. & pause & exit /b 1 )
set "GRAPPA_EXE=vodka.exe"
if "%GRAPPA_MVFG2%"=="1" set "GRAPPA_EXE=grappa-mvfg2.exe"
if "%GRAPPA_MVFG2%"=="1" if "%GRAPPA_MVFG21%"=="1" set "GRAPPA_EXE=grappa-mvfg21.exe"
if "%GRAPPA_EXE%"=="grappa-mvfg21.exe" if "%GRAPPA_MVFG22%"=="1" set "GRAPPA_EXE=grappa-mvfg22.exe"
if "%GRAPPA_EXE%"=="grappa-mvfg22.exe" if "%GRAPPA_GEOMETRY_V4%"=="1" set "GRAPPA_EXE=grappa-geometry4.exe"
if "%GRAPPA_EXE%"=="grappa-geometry4.exe" if "%GRAPPA_GEOMETRY_V5%"=="1" set "GRAPPA_EXE=grappa-geometry5.exe"
if not exist "%VODKA_ROOT%\%GRAPPA_EXE%" ( echo %GRAPPA_EXE% not found. & pause & exit /b 1 )
if not exist "%VODKA_ROOT%\d3d12.dll" ( echo d3d12.dll ^(the mesh shader patch^) not found beside vodka.exe: without it a GTX 10 draws no world. & pause & exit /b 1 )
if not exist "%VODKA_ROOT%\meshemu\tools\meshemu-conv.exe" ( echo meshemu\tools\meshemu-conv.exe not found: the mesh shader patch cannot convert shaders. & pause & exit /b 1 )
if not exist "%VODKA_ROOT%\D3D12\D3D12Core.dll" ( echo The DirectX 12 runtime is missing: run this once in this folder, then start again: & echo   powershell -ExecutionPolicy Bypass -Command "& .\scripts\get-runtimes.ps1 -Components D3D12,FSR" & pause & exit /b 1 )

rem The card: part of its name ("1080 Ti" if the PC has two GTX 10 cards). Unset: the card with the most VRAM.
set "LARP_ADAPTER=%GTX10_CARD%"
set "LARP_DISPLAY_MODE=borderless"
rem Output 1920x1080. Upscaler, its mode and sharpening are left to F10 (Picture), so they can be changed in game;
rem on a GTX 1080 Ti: FSR, mode balanced (about 23 fps) or quality (about 22), frame generator FSR, 2x.
set "LARP_RESOLUTION=1920x1080"
set "LARP_FSR_PATH=%VODKA_ROOT%\fsr"
rem "LARP_UPSCALER=fsr"
rem "LARP_UPSCALER_SCALE=0.4"
rem "LARP_SHARPENING=0.5"
rem No DLSS, Streamline, Reflex or frame generation on a GTX card.
set "LARP_DLSS_PATH="
set "LARP_STREAMLINE_DIR="
set "LARP_MFG_UNLOCKER="

rem No hardware ray tracing: every ray misses (no rainbow specks), the RT structures are not built.
set "LARP_RT_MISS=1"
set "LARP_RT=off"
rem Pascal has no native 16-bit shader math: VODKA's f16 translations (on by default) would be refused.
set "LARP_F16_NATIVE=0"
set "LARP_INTERP_HIGH_HALF=0"
rem 6 compile threads for the first compilation; in the world VODKA caps them at 2 (more crashed the GTX 10 driver).
if not defined LARP_PIPELINE_WORKERS set "LARP_PIPELINE_WORKERS=6"
rem VODKA 0.5.5's warm manifest (faster start) leaves mesh pipelines empty through the mesh shader patch:
rem black and missing models. Off: the start takes about 10 s more. LARP_WARM_MANIFEST=1 in config-gtx10.cmd tries it.
if not defined LARP_WARM_MANIFEST set "LARP_WARM_MANIFEST=0"
rem MVFG frame generation: a camera turn of more than 8 degrees between two frames shows the real frame
if not defined LARP_FG_TURN_RESET set "LARP_FG_TURN_RESET=8"

rem Programs left out: 3 indirect-light programs that walk RT structures nothing builds (white grain indoors).
rem The 34 heaviest mesh programs (tree and palm leaves, trails, heat haze: ~20 ms a frame on a GTX 1080)
rem are left out while F10 > "Tree leaves and heat haze" is off (the default); takes effect at the next start.
set "LARP_SKIP_PIPELINES=f22a76fcb967ee59,b58eb3ca6ee46427,f607780aa8e502d0"
set "LARP_FOLIAGE_PIPELINES=731a39171b568298,0689ff63c4110813,0bd4d80ad23b106b,0f50af1be3633c5d,0f879447719307b5,1b452f915a65af31,1da5c48360826443,1fa93fcea4869fa8,21bd00836e1dfae5,2261729d62078bd2,2eae3bf926b79044,42b6510162772158,43f1eb1e02831859,45f081396c2c59ba,5611868d96681884,65f77591e75b781c,66516eaaae261850,89a622617919c92a,93b71ecaee341239,969b0dc13fe4d6a0,99f5de5ca3f68845,adc5c689b0552cc2,b70dfc8aaa0649f6,cf9a75aeef0b1088,d1851dbae229da40,d62bc405f614313a,d9b6b0349db3f236,e448056c76f7cba9,e4bb2bfc0f37588a,f607be37ee4fba77,f9c79a2d484bd75a,fca4fd326dbece4d,fcb7cd662bb7c0fb,ff2afa5e9a460ff0"
rem Far sun shadow cascades without mesh objects (+3 %% fps, shorter shadows far away): GTX10_SHADOWS=far.
set "LARP_SKIP_SHADOW_MESH=%GTX10_SHADOWS%"

rem Stand-in for the indirect light (without RT, interiors would be black). Tuned live in ambient-live.txt,
rem re-read when it changes (keys: REGLAGES.md, in French).
set "LARP_AMBIENT=0.8"
set "LARP_AMBIENT_ASIDE=1"
set "LARP_AMBIENT_LIVE=%VODKA_ROOT%\ambient-live.txt"
if not exist "%VODKA_ROOT%\ambient-live.txt" copy /y "%VODKA_ROOT%\ambient-live-default.txt" "%VODKA_ROOT%\ambient-live.txt" >nul

set "LARP_PERF_OVERLAY=1"
set "LARP_PERF_OVERLAY_COMPACT=1"
if /i "%~1"=="precompile" set "LARP_PRELOAD=1"
if /i "%~1"=="dred" set "LARP_D3D12_DRED=1"

echo First start: 60,000 to 90,000 pipelines are compiled for your card (about 30 minutes to a few hours, once, and after
echo a driver update). Recommended graphics settings for a GTX 10 are in settings-gtx10.ini (apply them in F10).
if not exist "%VODKA_ROOT%\logs" mkdir "%VODKA_ROOT%\logs"
rem Mesh pairs seen in earlier runs converted to the fast "corner" path (a few seconds).
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%VODKA_ROOT%\meshemu-corner-maj.ps1"
pushd "%VODKA_ROOT%"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$log = Join-Path $env:VODKA_ROOT ('logs\vodka-gtx10-{0:yyyyMMdd-HHmmss}.log' -f (Get-Date)); Write-Host ('Log: ' + $log); & (Join-Path $env:VODKA_ROOT $env:GRAPPA_EXE) run $env:LARP_GAME_EXE --console series-s --execute 2>&1 | ForEach-Object -Begin { $w = New-Object IO.StreamWriter($log, $false, (New-Object Text.UTF8Encoding($false))); $w.AutoFlush = $true } -Process { $s = [string]$_; $w.WriteLine($s); $s } -End { $w.Close() }; exit $LASTEXITCODE"
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" pause
exit /b %RC%

:setup
echo.
echo  === VODKA GTX 10 profile: first setup ===
echo.
set "GAME="
set /p "GAME=Game folder, the one with game_scarlett_master.exe (you can drag it here): "
if not defined GAME ( echo No folder given. & pause & exit /b 1 )
set "GAME=%GAME:"=%"
if "%GAME:~-1%"=="\" set "GAME=%GAME:~0,-1%"
if not exist "%GAME%\game_scarlett_master.exe" ( echo game_scarlett_master.exe not found in "%GAME%" & pause & exit /b 1 )
> "%VODKA_ROOT%\config-gtx10.cmd" (
  echo rem VODKA GTX 10 profile ^(delete this file to be asked again^).
  echo set "GTX10_GAME=%GAME%"
  echo rem Part of the card's name; empty: the card with the most VRAM.
  echo set "GTX10_CARD=GTX 10"
  echo rem far: far sun shadows without mesh objects ^(+3 %% fps^).
  echo set "GTX10_SHADOWS="
)
echo Setup saved in config-gtx10.cmd.
exit /b 0
