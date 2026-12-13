# Builds the mesh shader patch (third-party\meshemu, GPL-3.0) and adds the GTX 10 (Pascal) profile to a VODKA
# release folder, so that VODKA runs on cards without mesh shaders.
#
#   powershell -ExecutionPolicy Bypass -File scripts\build-meshemu.ps1 [-Release <folder>] [-DxcDir <folder>] [-SkipBuild]
#
#   -Release    the extracted VODKA release folder (the one with vodka.exe); default dist\vodka-win64
#   -DxcDir     passed to meshemu's build.ps1 (a folder with dxc.exe, dxcompiler.dll, dxil.dll)
#   -SkipBuild  copy an earlier meshemu build only
#
# Needs what meshemu's build needs: Visual Studio 2022+ with "Desktop development with C++" (x64 tools, Windows SDK),
# Rust with the x86_64-pc-windows-msvc target, Python 3.8+. The d3d12.dll it makes uses AVX2.
#
# Adds to the release folder:
#   d3d12.dll                     the patch (loaded before Windows' own by the DLL search: the exe's folder first)
#   meshemu\                      its converter (tools\meshemu-conv.exe, dxcompiler.dll), licences, settings files
#   Play-GTX10.cmd                the launcher with the GTX 10 settings (pascal\Play-GTX10.cmd)
#   meshemu-corner-maj.ps1        converts mesh pairs seen in earlier runs to the fast "corner" path
#   ambient-live-default.txt      the indirect-light stand-in's live settings, copied to ambient-live.txt once
#   settings-gtx10.ini            recommended graphics settings
#   REGLAGES.md                   the stand-in's keys (French)
param([string]$Release, [string]$DxcDir, [switch]$SkipBuild)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$me = Join-Path $repo 'third-party\meshemu'
$pascal = Join-Path $repo 'pascal'
if (-not $Release) { $Release = Join-Path $repo 'dist\vodka-win64' }
if (-not (Test-Path (Join-Path $Release 'vodka.exe'))) { throw "no vodka.exe in $Release (build or extract VODKA first, or pass -Release)" }

if (-not $SkipBuild) {
    $buildArgs = @('-ExecutionPolicy', 'Bypass', '-File', (Join-Path $me 'build.ps1'))
    if ($DxcDir) { $buildArgs += @('-DxcDir', $DxcDir) }
    & powershell.exe @buildArgs
    if ($LASTEXITCODE) { throw "meshemu build failed ($LASTEXITCODE)" }
}

$version = (Get-Content (Join-Path $me 'VERSION') -Raw).Trim()
$built = Join-Path $me "dist\FF7R-Mesh-Shaderless-patch-$version\End\Binaries\Win64"
if (-not (Test-Path (Join-Path $built 'd3d12.dll'))) { throw "no meshemu build at $built" }

Copy-Item (Join-Path $built 'd3d12.dll') $Release -Force
$dest = Join-Path $Release 'meshemu'
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $built 'meshemu\*') $dest -Recurse -Force
# The GTX 10 pack's settings files for the patch (which mesh programs it skips, batches, corner draws).
Copy-Item (Join-Path $pascal 'meshemu\*') $dest -Force
foreach ($f in 'Play-GTX10.cmd', 'meshemu-corner-maj.ps1', 'ambient-live-default.txt', 'settings-gtx10.ini', 'REGLAGES.md') {
    Copy-Item (Join-Path $pascal $f) $Release -Force
}
'{0}  d3d12.dll' -f (Get-FileHash (Join-Path $Release 'd3d12.dll') -Algorithm SHA256).Hash
'{0}  meshemu\tools\meshemu-conv.exe' -f (Get-FileHash (Join-Path $dest 'tools\meshemu-conv.exe') -Algorithm SHA256).Hash
Write-Host "GTX 10 files added to ${Release}: start it from the VODKA launcher (or Play-GTX10.cmd)" -ForegroundColor Green
