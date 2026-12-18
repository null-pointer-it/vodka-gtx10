$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$dxc = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\dxc.exe" |
    Sort-Object FullName -Descending | Select-Object -First 1
if (!$dxc) { throw 'Windows SDK DXC required' }
foreach ($tier in @(@('low','60.0','1.0'),@('medium','120.0','0.5'),@('high','220.0','0.25'))) {
    $dir = Join-Path $root "target\leaves\$($tier[0])"
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    foreach ($hash in '6539386abadf88c7','64ea0f3428db6a24') {
        & $dxc.FullName -T ps_6_6 -E main -O3 -Qstrip_debug -Qstrip_reflect "-DGRAPPA_LEAF_DISTANCE=$($tier[1])" "-DGRAPPA_LEAF_BIAS=$($tier[2])" -Fo "$dir\$hash.pixel.dxil" "$root\shaders\replace\$hash.pixel.hlsl"
        if ($LASTEXITCODE) { throw "Failed to compile $hash" }
    }
}
