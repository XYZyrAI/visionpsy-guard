param(
    [string]$LlamaDir = $(if ($env:VISIONPSY_LLAMA_DIR) { $env:VISIONPSY_LLAMA_DIR } else { "D:\AI\visionpsy\bin" }),
    [string]$ModelPath = $(if ($env:VISIONPSY_MODEL_PATH) { $env:VISIONPSY_MODEL_PATH } else { "D:\AI\visionpsy\models\VisionPsy2-850M-q8_0.gguf" }),
    [string]$MmprojPath = $(if ($env:VISIONPSY_MMPROJ_PATH) { $env:VISIONPSY_MMPROJ_PATH } else { "D:\AI\visionpsy\models\mmproj-VisionPsy2-850M-q8.gguf" }),
    [string]$BindHost = $(if ($env:VISIONPSY_HOST) { $env:VISIONPSY_HOST } else { "127.0.0.1" }),
    [int]$Port = $(if ($env:VISIONPSY_PORT) { [int]$env:VISIONPSY_PORT } else { 18080 }),
    [int]$CtxSize = $(if ($env:VISIONPSY_CTX_SIZE) { [int]$env:VISIONPSY_CTX_SIZE } else { 16384 }),
    [int]$GpuLayers = $(if ($env:VISIONPSY_NGL) { [int]$env:VISIONPSY_NGL } else { 99 }),
    [int]$ImageMinTokens = $(if ($env:VISIONPSY_IMAGE_MIN_TOKENS) { [int]$env:VISIONPSY_IMAGE_MIN_TOKENS } else { 2048 }),
    [int]$ImageMaxTokens = $(if ($env:VISIONPSY_IMAGE_MAX_TOKENS) { [int]$env:VISIONPSY_IMAGE_MAX_TOKENS } else { 16384 }),
    [ValidateSet("off", "on", "auto")]
    [string]$Reasoning = $(if ($env:VISIONPSY_REASONING) { $env:VISIONPSY_REASONING } else { "off" }),
    [switch]$UseLegacyChatTemplateKwargs,
    [switch]$Background,
    [int]$WaitHealthSeconds = 60,
    [string]$LogFile = ""
)

$ErrorActionPreference = "Stop"

# Protect reserved Antigravity local tracker ports.
if ($Port -in @(47821, 47822, 47823)) {
    throw "Port $Port is reserved by Antigravity persistent local services (47821-47823). Pick another port (default 18080)."
}

$ServerExe = Join-Path $LlamaDir "llama-server.exe"
if (-not (Test-Path $ServerExe)) {
    throw "llama-server.exe not found at $ServerExe. Set VISIONPSY_LLAMA_DIR or pass -LlamaDir."
}
if (-not (Test-Path $ModelPath)) {
    throw "Model GGUF not found at $ModelPath. Set VISIONPSY_MODEL_PATH or pass -ModelPath."
}
if (-not (Test-Path $MmprojPath)) {
    throw "mmproj GGUF not found at $MmprojPath. Set VISIONPSY_MMPROJ_PATH or pass -MmprojPath."
}

$Existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Existing) {
    throw "Port $Port is already in use by PID $($Existing[0].OwningProcess)."
}

$ArgsList = @(
    "-m", $ModelPath,
    "--mmproj", $MmprojPath,
    "--host", $BindHost,
    "--port", "$Port",
    "-c", "$CtxSize",
    "-ngl", "$GpuLayers",
    "--image-min-tokens", "$ImageMinTokens",
    "--image-max-tokens", "$ImageMaxTokens",
    "--jinja"
)
if ($UseLegacyChatTemplateKwargs) {
    $FlagSummary = "--chat-template-kwargs '{`"enable_thinking`":false}'"
    $ArgsList += @("--chat-template-kwargs", '{"enable_thinking":false}')
} else {
    $FlagSummary = "--reasoning $Reasoning"
    $ArgsList += @("--reasoning", $Reasoning)
}

Write-Host "Starting llama-server: $ServerExe"
Write-Host "  Model:  $ModelPath"
Write-Host "  Mmproj: $MmprojPath"
Write-Host "  URL:    http://${BindHost}:${Port}"
Write-Host "  Flags:  -c $CtxSize -ngl $GpuLayers --image-min-tokens $ImageMinTokens --image-max-tokens $ImageMaxTokens --jinja $FlagSummary"

if ($Background) {
    $QuotedArgs = $ArgsList | ForEach-Object {
        $a = [string]$_
        $escaped = $a.Replace('"', '\"')
        if ($escaped -match '\s' -or $a -ne $escaped) {
            "`"$escaped`""
        } else {
            $escaped
        }
    }
    $StartParams = @{
        FilePath     = $ServerExe
        ArgumentList = ($QuotedArgs -join ' ')
        PassThru     = $true
        WindowStyle  = "Hidden"
    }
    if ($LogFile) {
        $LogDir = Split-Path -Parent $LogFile
        if ($LogDir -and -not (Test-Path $LogDir)) {
            New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
        }
        $ErrLog = "$LogFile.err"
        $StartParams["RedirectStandardOutput"] = $LogFile
        $StartParams["RedirectStandardError"] = $ErrLog
    }
    $Proc = Start-Process @StartParams
    $Deadline = (Get-Date).AddSeconds($WaitHealthSeconds)
    $HealthUrl = "http://${BindHost}:${Port}/health"
    $Ready = $false
    while ((Get-Date) -lt $Deadline) {
        if ($Proc.HasExited) {
            throw "llama-server exited early with code $($Proc.ExitCode)."
        }
        try {
            $Resp = Invoke-WebRequest -Uri $HealthUrl -UseBasicParsing -TimeoutSec 2
            if ($Resp.StatusCode -eq 200) {
                $Ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $Ready) {
        try { Stop-Process -Id $Proc.Id -Force -ErrorAction SilentlyContinue } catch {}
        throw "llama-server failed health check at $HealthUrl within ${WaitHealthSeconds}s."
    }
    Write-Host "READY PID=$($Proc.Id) URL=http://${BindHost}:${Port}"
    Write-Output $Proc.Id
} else {
    & $ServerExe @ArgsList
    exit $LASTEXITCODE
}
