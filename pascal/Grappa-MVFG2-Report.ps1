param([string]$Log)
$ErrorActionPreference = 'Stop'
if (!$Log) {
    $Log = (Get-ChildItem -LiteralPath "$PSScriptRoot\logs" -Filter 'vodka-gtx10-*.log' -File |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
if (!$Log) { throw 'No session log found' }

# The title reports its sampled draw rate every five seconds. Extra presents
# are counted every second. Exclude windows spanning a context change.
$rows = @{}
$size = 'unknown'
$changed = $true
$pending = @()
$hitches = 0
$stream = [IO.File]::Open((Resolve-Path -LiteralPath $Log).Path, 'Open', 'Read', 'ReadWrite')
$reader = [IO.StreamReader]::new($stream)
try {
    while ($null -ne ($line = $reader.ReadLine())) {
        $line = $line -replace '\x1b\[[\d;]*m',''
        if ($line -match 'MVFG frame generation: context made .*render=(\d+x\d+)') {
            $size = $Matches[1]
            $changed = $true
        } elseif ($line -match 'GRAPPA MVFG2: title frames and successful extra presents') {
            $sample = @{}
            foreach ($item in [regex]::Matches($line, '(\w+)=([0-9.]+)')) {
                $sample[$item.Groups[1].Value] = [double]::Parse($item.Groups[2].Value, [cultureinfo]::InvariantCulture)
            }
            if ($sample.seconds -gt 0 -and $sample.ContainsKey('interpolated')) { $pending += $sample }
        } elseif ($line -match 'hitch: frame interval exceeded threshold') {
            $hitches++
        } elseif ($line -match ' fps, .* (\d+) draws/frame') {
            if (!$changed -and [int]$Matches[1] -gt 1000 -and $pending.Count -gt 0) {
                if (!$rows.ContainsKey($size)) { $rows[$size] = @{} }
                $r = $rows[$size]
                $r.hitches += $hitches
                foreach ($entry in $pending) {
                    foreach ($key in 'seconds','frames','presented','interpolated','repeats','dropped','resets','failed','turns') {
                        $r[$key] += $entry[$key]
                    }
                }
            }
            $changed = $false
            $pending = @()
            $hitches = 0
        }
    }
} finally { $reader.Dispose() }
if (!$rows.Count) { Write-Warning 'No complete MVFG 2 gameplay windows found.'; return }
foreach ($key in $rows.Keys) {
    $r = $rows[$key]
    [pscustomobject]@{
        Render = $key
        Seconds = [math]::Round($r.seconds,1)
        BaseFPS = [math]::Round($r.frames / $r.seconds,2)
        BaseMs = [math]::Round(1000 * $r.seconds / $r.frames,2)
        ExtraPresentsPerSec = [math]::Round($r.presented / $r.seconds,2)
        InterpolatedPerSec = [math]::Round($r.interpolated / $r.seconds,2)
        Repeats = $r.repeats
        Drops = $r.dropped
        Resets = $r.resets
        Failures = $r.failed
        TurningFrames = $r.turns
        HitchesPerMin = [math]::Round(60 * $r.hitches / $r.seconds,2)
    }
}
