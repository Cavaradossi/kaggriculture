[CmdletBinding()]
param(
    [switch]$Worker,
    [string]$BeamList = '16,32',
    [int]$Workers = 3
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) {
    $pythonExe = 'D:\project\kaggriculture\.venv\Scripts\python.exe'
}
if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Python environment not found: $pythonExe"
}

$resultRoot = Join-Path $repoRoot 'src\agent\experiments\results\frontier_oracle_gap_reverify'
$metadataPath = Join-Path $resultRoot 'beam_plateau_process.json'
$stdoutPath = Join-Path $resultRoot 'beam_plateau.stdout.log'
$stderrPath = Join-Path $resultRoot 'beam_plateau.stderr.log'
$beams = @($BeamList.Split(',') | ForEach-Object { [int]$_.Trim() })
if ($beams.Count -eq 0 -or @($beams | Where-Object { $_ -lt 1 }).Count -gt 0) {
    throw "Invalid beam list: $BeamList"
}

if ($Worker) {
    Set-Location -LiteralPath $repoRoot
    foreach ($beam in $beams) {
        $outputPath = "src/agent/experiments/results/frontier_oracle_gap_reverify/beam${beam}_sweep.json"
        $arguments = @(
            'tools/run_b_dp_on_tetsuya8.py'
            '--days', '1-30'
            '--beam', [string]$beam
            '--workers', [string]$Workers
            '--episode-ids', '94355264,94355263,94324507'
            '--harness', 'beam_plateau_v1'
            '--out', $outputPath
        )
        & $pythonExe @arguments
        $exitCode = $LASTEXITCODE
        if ($exitCode -ne 0) {
            throw "beam $beam failed with exit code $exitCode"
        }
    }
    exit 0
}

New-Item -ItemType Directory -Path $resultRoot -Force | Out-Null
if (Test-Path -LiteralPath $metadataPath) {
    $previous = Get-Content -Raw -LiteralPath $metadataPath | ConvertFrom-Json
    if ($previous.pid -and (Get-Process -Id $previous.pid -ErrorAction SilentlyContinue)) {
        throw "Plateau sweep is already running with PID $($previous.pid)"
    }
}

$pwshExe = (Get-Process -Id $PID).Path
$argumentList = @(
    '-NoLogo'
    '-NoProfile'
    '-NonInteractive'
    '-File'
    $PSCommandPath
    '-Worker'
    '-BeamList'
    $BeamList
    '-Workers'
    [string]$Workers
)

$startParams = @{
    FilePath = $pwshExe
    ArgumentList = $argumentList
    WorkingDirectory = $repoRoot
    RedirectStandardOutput = $stdoutPath
    RedirectStandardError = $stderrPath
    WindowStyle = 'Hidden'
    PassThru = $true
}
$process = Start-Process @startParams

$metadata = [ordered]@{
    kind = 'b_dp_plateau_background_process'
    pid = $process.Id
    started_at = (Get-Date).ToUniversalTime().ToString('o')
    beams = @($beams)
    workers = $Workers
    stdout = (Resolve-Path -LiteralPath $stdoutPath).Path.Replace('\', '/')
    stderr = (Resolve-Path -LiteralPath $stderrPath).Path.Replace('\', '/')
}
$metadata | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $metadataPath -Encoding utf8
$metadata | ConvertTo-Json -Depth 3
