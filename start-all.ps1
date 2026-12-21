# PACS-mini: Start all production services (Docker + DB/Orthanc + Backend + Chatbot + Frontend + Cloudflare Tunnel)
# Safe to run multiple times (idempotent) — skips services whose ports are already listening.
# Usage:  powershell -ExecutionPolicy Bypass -File .\start-all.ps1

$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$logDir = Join-Path $root 'logs'
New-Item -ItemType Directory -Force $logDir | Out-Null
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;C:\Program Files\nodejs;C:\Program Files\Python312;" + $env:Path

# 0. Tu dong nhan dien ban Windows Gaming (No Hyper-V): khong bat Docker/PACS, tat Cloudflared
$hypervisorOn = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent
if (-not $hypervisorOn) {
    Write-Host "[GAMING MODE] Hyper-V dang tat (Windows 10 - Gaming). Bo qua khoi dong PACS/Docker." -ForegroundColor Yellow
    if (Get-Service Cloudflared -ErrorAction SilentlyContinue) {
        Stop-Service Cloudflared -Force -ErrorAction SilentlyContinue
    }
    exit 0
}

function Test-PortListening([int]$Port) {
    return [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}

function Start-DetachedHidden([string]$CommandLine, [string]$WorkingDir) {
    $startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
    $res = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
        CommandLine = $CommandLine
        CurrentDirectory = $WorkingDir
        ProcessStartupInformation = $startup
    }
    return $res.ProcessId
}

# 1. Cloudflare Tunnel Windows Service (pacs.noace.dev)
if (Get-Service Cloudflared -ErrorAction SilentlyContinue) {
    Start-Service Cloudflared -ErrorAction SilentlyContinue
    Write-Host "[OK] Cloudflared tunnel service running" -ForegroundColor Green
}

# 2. Docker Desktop
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Starting Docker Desktop..." -ForegroundColor Cyan
    if (-not (Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue)) {
        Start-DetachedHidden '"C:\Program Files\Docker\Docker\Docker Desktop.exe"' $root | Out-Null
    }
    $deadline = (Get-Date).AddMinutes(5)
    do { Start-Sleep 5; docker info *> $null } until ($LASTEXITCODE -eq 0 -or (Get-Date) -gt $deadline)
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Docker Desktop is not ready within 5 minutes."
        exit 1
    }
}

# 3. Containers (PostgreSQL + Orthanc + pgAdmin)
Write-Host "Ensuring containers are up..." -ForegroundColor Cyan
Push-Location $root
docker compose up -d
Pop-Location
$pgDeadline = (Get-Date).AddMinutes(2)
do {
    Start-Sleep 2
    $s = docker inspect -f '{{.State.Health.Status}}' pacs-postgres 2>$null
} until ($s -eq 'healthy' -or (Get-Date) -gt $pgDeadline)
Write-Host "[OK] PostgreSQL is $s" -ForegroundColor Green

# 4. Backend (:8000)
if (-not (Test-PortListening 8000)) {
    $cmd = "cmd.exe /c `"set PYTHONIOENCODING=utf-8&& `"$root\backend-v2\venv\Scripts\python.exe`" -m uvicorn main:app --host 127.0.0.1 --port 8000 >> `"$logDir\backend.log`" 2>&1`""
    $pidBe = Start-DetachedHidden $cmd "$root\backend-v2"
    Write-Host "[STARTED] Backend (:8000) pid=$pidBe" -ForegroundColor Green
} else {
    Write-Host "[OK] Backend (:8000) already running" -ForegroundColor Green
}

# 5. Chatbot (:8001)
if (-not (Test-PortListening 8001)) {
    $cmd = "cmd.exe /c `"set PYTHONIOENCODING=utf-8&& `"$root\chatbot\venv\Scripts\python.exe`" main.py >> `"$logDir\chatbot.log`" 2>&1`""
    $pidCb = Start-DetachedHidden $cmd "$root\chatbot"
    Write-Host "[STARTED] Chatbot (:8001) pid=$pidCb" -ForegroundColor Green
} else {
    Write-Host "[OK] Chatbot (:8001) already running" -ForegroundColor Green
}

# 6. Frontend Production Preview (:4173)
if (-not (Test-PortListening 4173)) {
    $cmd = "cmd.exe /c `"`"C:\Program Files\nodejs\node.exe`" `"$root\frontend-react\node_modules\vite\bin\vite.js`" preview --host 127.0.0.1 --port 4173 --strictPort >> `"$logDir\frontend.log`" 2>&1`""
    $pidFe = Start-DetachedHidden $cmd "$root\frontend-react"
    Write-Host "[STARTED] Frontend (:4173) pid=$pidFe" -ForegroundColor Green
} else {
    Write-Host "[OK] Frontend (:4173) already running" -ForegroundColor Green
}

Write-Host ""
Write-Host "Public Web : https://pacs.noace.dev" -ForegroundColor Green
Write-Host "Local Web  : http://127.0.0.1:4173" -ForegroundColor Green
Write-Host "Backend    : http://localhost:8000/docs" -ForegroundColor Green
Write-Host "Chatbot    : http://localhost:8001/docs" -ForegroundColor Green
Write-Host "Orthanc    : http://localhost:8042" -ForegroundColor Green
Write-Host "pgAdmin    : http://localhost:5050" -ForegroundColor Green
