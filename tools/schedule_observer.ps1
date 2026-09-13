param(
    [ValidateSet('Install', 'Status', 'Remove')]
    [string]$Action = 'Status',
    [string]$Workspace = 'D:\project\kaggriculture',
    [string]$Python = '',
    [string]$TaskName = 'Kaggriculture Competition Observer',
    [ValidateRange(1, 24)]
    [int]$IntervalHours = 8
)
$ErrorActionPreference = 'Stop'
$workspacePath = (Resolve-Path -LiteralPath $Workspace).Path
if (-not $Python) { $Python = Join-Path $workspacePath '.venv\Scripts\python.exe' }
$pythonPath = (Resolve-Path -LiteralPath $Python).Path
$windowless = Join-Path (Split-Path -Parent $pythonPath) 'pythonw.exe'
if (Test-Path -LiteralPath $windowless) { $pythonPath = $windowless }
$scriptPath = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'observe_competition.py')).Path
if ($Action -eq 'Status') {
    Get-ScheduledTask -TaskName $TaskName | Get-ScheduledTaskInfo
    exit
}
if ($Action -eq 'Remove') {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    exit
}
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw "Task already exists: $TaskName. Inspect it before replacing."
}
# Arguments contain only resolved paths, no shell command or user credentials.
if ($scriptPath.Contains('"') -or $workspacePath.Contains('"')) { throw 'Invalid path quoting' }
$arguments = '"{0}" run --workspace "{1}"' -f $scriptPath, $workspacePath
$taskAction = New-ScheduledTaskAction -Execute $pythonPath -Argument $arguments -WorkingDirectory $workspacePath
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Hours $IntervalHours)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $taskAction -Trigger $trigger -Settings $settings -Principal $principal -Description 'Bounded Kaggriculture observation cache; no agent execution, strategy changes or uploads.'
Get-ScheduledTask -TaskName $TaskName | Get-ScheduledTaskInfo
