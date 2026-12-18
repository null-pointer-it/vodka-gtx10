# Install the official pinned package without merging into a previous installation.
param([Parameter(Mandatory)][string]$GrappaDir, [string]$Archive)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $GrappaDir).Path
if (!(Test-Path -LiteralPath (Join-Path $root 'grappa-core.exe') -PathType Leaf)) { throw 'GRAPPA core not found' }
$dest = Join-Path $root 'VIrage'
if (Test-Path -LiteralPath $dest) { throw 'VIrage folder already exists' }
$name = 'virage-v0.7.2-win-x64'
$hash = 'f460b2c2f6192d60245040e6ea99ec708b5ce478471a0e466d0d54da227108f5'
if (!$Archive) {
    $Archive = Join-Path $env:TEMP "$name-$([guid]::NewGuid()).zip"
    Invoke-WebRequest "https://github.com/VIrage-bench/VIrage/releases/download/v0.7.2/$name.zip" -OutFile $Archive
}
if ((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash -ne $hash) { throw 'VIrage archive SHA-256 mismatch' }
$stage = Join-Path $root ".virage-$([guid]::NewGuid())"
Expand-Archive -LiteralPath $Archive -DestinationPath $stage
$source = Join-Path $stage $name
foreach ($file in 'virage.exe','tools\virage.dll','tracks\virage-reference.toml','licenses\VIrage.txt') {
    if (!(Test-Path -LiteralPath (Join-Path $source $file) -PathType Leaf)) {throw "Missing $file"}
}
[System.IO.Directory]::Move($source,$dest)
[System.IO.Directory]::Delete($stage,$false)
Get-FileHash -LiteralPath (Join-Path $dest 'virage.exe')
