param(
    [int]$Port = $(if ($env:VISIONPSY_PORT) { [int]$env:VISIONPSY_PORT } else { 18080 })
)

$ErrorActionPreference = "Stop"

if ($Port -in @(47821, 47822, 47823)) {
    throw "Port $Port is reserved by Antigravity persistent local services (47821-47823)."
}

$Listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if (-not $Listeners) {
    Write-Host "No process listening on port $Port."
    exit 0
}

$Pids = $Listeners | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($TargetPid in $Pids) {
    $Proc = Get-Process -Id $TargetPid -ErrorAction SilentlyContinue
    if (-not $Proc) { continue }
    if ($Proc.ProcessName -notlike "llama-server*") {
        Write-Warning "Skipping PID $TargetPid ($($Proc.ProcessName)) on port $Port because it is not llama-server."
        continue
    }
    Write-Host "Stopping llama-server PID $TargetPid on port $Port..."
    Stop-Process -Id $TargetPid -Force -ErrorAction Stop
    Write-Host "Stopped PID $TargetPid."
}
