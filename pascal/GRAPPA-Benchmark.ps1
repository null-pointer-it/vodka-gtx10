param([Parameter(Mandatory)][string]$Log,[Parameter(Mandatory)][string]$Profile)
$ErrorActionPreference='Stop'
$inv=[Globalization.CultureInfo]::InvariantCulture
function Read-Metric([string]$Line,[string]$Key) {
    if ($Line -match ("\b"+$Key+"=([\d.]+)")) { return [double]::Parse($Matches[1],$inv) }
    throw "Metrica assente - $Key"
}
function Mean($Rows,$Field) {
    return [math]::Round(($Rows | Measure-Object -Property $Field -Average).Average,3)
}
$frames=[Collections.Generic.List[double]]::new()
$block=[Collections.Generic.List[double]]::new()
$bins=[Collections.Generic.List[object]]::new()
$warm=0.0
$duration=0.0
$render='n/d'
$fg=$null
$start=''
foreach($raw in [IO.File]::ReadLines((Resolve-Path -LiteralPath $Log).Path)) {
    $line=$raw -replace '\x1b\[[\d;]*m',''
    if($line -match 'MVFG frame generation: context made .*render=(\d+x\d+)') {
        $render=$Matches[1]
        $warm=0; $duration=0; $frames.Clear(); $bins.Clear(); $block.Clear(); $fg=$null
    } elseif($line -match 'hitch: frame interval exceeded threshold dt_ms=([\d.]+)') {
        $block.Add([double]::Parse($Matches[1],$inv))
    } elseif($line.Contains('GRAPPA MVFG2:')) {
        $fg=$line
    } elseif($line.Contains('GRAPPA MVFG22:')) {
        $draws=Read-Metric $line 'draws'
        $count=$block.Count
        $seconds=if($fg){Read-Metric $fg 'seconds'}else{$count/(Read-Metric $line 'fps')}
        $ok=$draws -gt 1000 -and $count -gt 0 -and $seconds -gt 0
        if($fg) {
            $ok=$ok -and (Read-Metric $fg 'unfocused') -eq 0 -and [math]::Abs($count-(Read-Metric $fg 'frames')) -le 1
        }
        if(!$ok) {
            $warm=0; $duration=0; $frames.Clear(); $bins.Clear()
        } elseif($warm -lt 10) {
            $warm+=$seconds
        } else {
            if(!$frames.Count){$start=$line.Split(' ')[0]}
            $frames.AddRange($block)
            $duration+=$seconds
            $bins.Add([pscustomobject]@{
                Draws=$draws; Lists=Read-Metric $line 'lists_ms'; Prep=Read-Metric $line 'prep_ms'
                Wait=Read-Metric $line 'gpu_wait_ms'
                Extra=if($fg){Read-Metric $fg 'interpolated'}else{0}
                Dropped=if($fg){Read-Metric $fg 'dropped'}else{0}
            })
            if($duration -ge 45){break}
        }
        $block.Clear(); $fg=$null
    }
}
if($duration -lt 45){throw 'Benchmark incompleto. Servono 10 s di riscaldamento e 45 s continuativi in gioco.'}
$frames.Sort()
$n=$frames.Count
function Percentile([double]$p){return $frames[[int][math]::Ceiling($p*$n)-1]}
$tail=[int][math]::Ceiling($n/100)
$low=1000/($frames.GetRange($n-$tail,$tail)|Measure-Object -Average).Average
$extra=($bins|Measure-Object -Property Extra -Sum).Sum
$fps=$n/$duration
$folder=Split-Path -Parent $Log
$prev=Get-ChildItem -LiteralPath $folder -Filter 'benchmark-*.json' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$report=[ordered]@{
    Profile=$Profile; Log=[IO.Path]::GetFileName($Log); FirstSampleUTC=$start; Render=$render
    Seconds=[math]::Round($duration,2); Frames=$n; RealFPS=[math]::Round($fps,3)
    GeneratedFPS=[math]::Round($extra/$duration,3); TotalFPS=[math]::Round(($n+$extra)/$duration,3)
    Dropped=($bins|Measure-Object -Property Dropped -Sum).Sum
    MeanMS=[math]::Round(1000/$fps,3); P50MS=Percentile 0.50; P95MS=Percentile 0.95
    P99MS=Percentile 0.99; MaxMS=$frames[$n-1]; Low1FPS=[math]::Round($low,2)
    Draws=Mean $bins Draws; ListsMS=Mean $bins Lists; PrepMS=Mean $bins Prep; GPUWaitMS=Mean $bins Wait
}
$msg="Benchmark  |  $($report.RealFPS) FPS reali  |  $($report.TotalFPS) totali  |  $($report.MeanMS) ms  |  1% low $($report.Low1FPS) FPS"
if($prev){
    $old=Get-Content -Raw -LiteralPath $prev.FullName | ConvertFrom-Json
    $report.Previous=$prev.Name
    if($old.Draws -gt 0 -and [math]::Abs($report.Draws/$old.Draws-1) -le 0.10 -and $old.Render -eq $render -and $old.Profile.EndsWith(' base') -eq $Profile.EndsWith(' base')){
        $report.DeltaFPS=[math]::Round($report.RealFPS-$old.RealFPS,3)
        $report.DeltaMS=[math]::Round($report.MeanMS-$old.MeanMS,3)
        $msg+="  |  Differenza $($report.DeltaFPS) FPS, $($report.DeltaMS) ms"
    }else{$msg+='  |  Carico o impostazioni differenti, confronto escluso.'}
}
$report | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $folder ('benchmark-'+[IO.Path]::GetFileNameWithoutExtension($Log)+'.json'))
$msg
