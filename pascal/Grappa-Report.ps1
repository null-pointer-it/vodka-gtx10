param([string]$Log = "$PSScriptRoot\meshemu\meshemu.log")
$ErrorActionPreference = 'Stop'
$rows = @{}
$groups = @{}
$seconds = 0
$duration = 0
$lost = 0
$idle = 0
$stream = [IO.File]::Open((Resolve-Path -LiteralPath $Log).Path, 'Open', 'Read', 'ReadWrite')
$reader = [IO.StreamReader]::new($stream)
try {
while ($null -ne ($line = $reader.ReadLine())) {
    if ($line -match 'gpuprof: ---- ([\d.]+) s,') {
        $duration = [double]$Matches[1]
        # Mesh activity is a proxy for gameplay, not a game-state signal.
        if ($line -match 'ring reuse') { $lost++; $duration = 0 }
        elseif ($line -notmatch 'mesh emulation \d+ \((\d+)\)' -or [int]$Matches[1] -lt 1000) {
            $idle++
            $duration = 0
        }
        $seconds += $duration
        if ($duration -gt 0) {
            foreach ($part in [regex]::Matches($line, '(draws|dispatches|indirect|copies|mesh emulation) (\d+) \((\d+)')) {
                $groups[$part.Groups[1].Value] += [double]$part.Groups[2].Value * $duration
            }
        }
    } elseif ($duration -gt 0 -and $line -match 'gpuprof:\s+\d+\.\s+([\d.]+) ms/s .*?us/call\s+(.+?)(?:\s+\[.*)?$') {
        $rows[$Matches[2]] += [double]$Matches[1] * $duration
    }
}
} finally { $reader.Dispose() }
Write-Host "Excluded intervals: $lost overwritten, $idle low mesh activity (<1000 calls/s)"
if (!$seconds -or !$rows.Count) { Write-Warning 'No complete high-activity GPU intervals. No ranking available.'; return }
Write-Host "GRAPPA | $seconds s | GPU time by category (work can overlap)"
$groups.GetEnumerator() | Sort-Object Value -Descending | Format-Table @{n='GPU ms/s';e={[math]::Round($_.Value / $seconds,2)}}, @{n='Category';e={$_.Key}} | Out-Host
Write-Host "Pipeline lower bounds from MeshEmu top 40 per interval"
$rows.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 10 @{n='GPU ms/s';e={[math]::Round($_.Value / $seconds,2)}}, @{n='Pipeline';e={$_.Key}}
