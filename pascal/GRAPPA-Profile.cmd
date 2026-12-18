@echo off
setlocal
set "GRAPPA_COMPACT_CACHE=1"
set "GRAPPA_VARIANTS="
set "GRAPPA_GEOMETRY="
set "GRAPPA_GEOMETRY_V2="
set "GRAPPA_GEOMETRY_V3="
set "GRAPPA_INDIRECT="
set "GRAPPA_COMPUTE2="
set "GRAPPA_NO_PROFILE="
if /i "%~1"=="compute" set "GRAPPA_VARIANTS=1"
if /i "%~1"=="geometry" set "GRAPPA_GEOMETRY=1"
if /i "%~1"=="geometry2" (
    set "GRAPPA_GEOMETRY=1"
    set "GRAPPA_GEOMETRY_V2=1"
    if /i "%~3"=="indirect" set "GRAPPA_INDIRECT=1"
    if /i "%~3"=="indirect" if /i "%~4"=="compute2" set "GRAPPA_COMPUTE2=1"
)
if /i "%~1"=="geometry3" (
    set "GRAPPA_GEOMETRY=1"
    set "GRAPPA_GEOMETRY_V2=1"
    set "GRAPPA_GEOMETRY_V3=1"
)
if /i "%~2"=="play" set "GRAPPA_NO_PROFILE=1"
cd /d "%~dp0" || exit /b 1
set "LOCALAPPDATA=%~dp0state\local"
set "APPDATA=%~dp0state\roaming"
set "LARP_DATA_DIR=%~dp0state\data"
if not defined LARP_CACHE_DIR set "LARP_CACHE_DIR=%~dp0state\cache"
for %%D in (local roaming data cache) do if not exist "state\%%D" mkdir "state\%%D"
if not exist "meshemu\gpuprof.txt" type nul > "meshemu\gpuprof.txt"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $p='meshemu\meshemu.log'; if(Test-Path $p){New-Item -ItemType Directory -Force logs | Out-Null; Move-Item -LiteralPath $p -Destination ('logs\meshemu-{0:yyyyMMdd-HHmmss-fff}.log' -f (Get-Date))}"
if errorlevel 1 (
    echo Cannot archive MeshEmu log. Wait for the game and converter to finish, then retry.
    pause
    exit /b 1
)
if exist "state\geometry-build\d3d12.dll" (
    powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if(Get-Process vodka -ErrorAction SilentlyContinue){throw 'Close the game before updating GRAPPA'}; $src='state\geometry-build\d3d12.dll'; $hash=(Get-FileHash $src).Hash; if($hash -ne (Get-FileHash '.\d3d12.dll').Hash){Copy-Item $src '.\grappa-new.dll' -Force; if((Get-FileHash '.\grappa-new.dll').Hash -ne $hash){throw 'Bad copy'}; [IO.File]::Replace((Resolve-Path '.\grappa-new.dll').Path,(Resolve-Path '.\d3d12.dll').Path,(Join-Path $PWD ('state\previous-'+[guid]::NewGuid()+'.dll')))}"
    if errorlevel 1 (
        pause
        exit /b 1
    )
)
call "%~dp0Play-GTX10.cmd"
if errorlevel 1 exit /b 1
if defined GRAPPA_NO_PROFILE exit /b 0
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Grappa-Report.ps1"
pause
