# scripts/e2e_smoke.ps1 — End-to-end smoke test (Windows PowerShell)
# Usage: .\scripts\e2e_smoke.ps1 [-BaseUrl "http://localhost:8000"]

param(
    [string]$BaseUrl = "http://localhost:8000",
    [string]$User = "dr.nam",
    [string]$Pass = "doctor123"
)

$ErrorActionPreference = "Stop"

function Fail($msg) { Write-Host "FAIL: $msg" -ForegroundColor Red; exit 1 }
function Ok($msg) { Write-Host "OK: $msg" -ForegroundColor Green }

Write-Host "=== PACS++ E2E Smoke ==="
Write-Host "BASE=$BaseUrl"

# 1. Health
try {
    $health = Invoke-RestMethod -Uri "$BaseUrl/health" -Method Get
    if ($health.status -notin @("ok", "unhealthy")) { Fail "health unexpected status" }
} catch { Fail "health unreachable: $_" }
Ok "health ($($health.status))"

# 2. Login
try {
    $loginBody = @{ username = $User; password = $Pass } | ConvertTo-Json
    $login = Invoke-RestMethod -Uri "$BaseUrl/api/auth/login" -Method Post `
        -ContentType "application/json" -Body $loginBody
    $token = $login.access_token
    if (-not $token) { Fail "no access_token" }
} catch { Fail "login: $_" }
Ok "login ($User)"

$headers = @{ Authorization = "Bearer $token" }

# 3. Worklist
try {
    $wl = Invoke-RestMethod -Uri "$BaseUrl/api/worklist?page_size=5" -Headers $headers
} catch { Fail "worklist: $_" }
Ok "worklist"

# 4. Ask semantic
try {
    $askBody = @{ question = "tổn thương phổi dạng nốt" } | ConvertTo-Json -Compress
    $ask = Invoke-RestMethod -Uri "$BaseUrl/api/ask" -Method Post `
        -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([System.Text.Encoding]::UTF8.GetBytes($askBody))
    if ($ask.intent -ne "SEMANTIC") { Fail "expected SEMANTIC got $($ask.intent)" }
    if (-not $ask.rag_results -or $ask.rag_results.Count -lt 1) { Fail "no rag_results" }
} catch { Fail "ask semantic: $_" }
Ok "ask semantic (rag_results=$($ask.rag_results.Count))"

# 5. Ask refusal
try {
    $refBody = @{ question = "có phải ung thư không" } | ConvertTo-Json -Compress
    $ref = Invoke-RestMethod -Uri "$BaseUrl/api/ask" -Method Post `
        -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([System.Text.Encoding]::UTF8.GetBytes($refBody))
    if (-not $ref.refused) { Fail "expected refused=true" }
} catch { Fail "ask refusal: $_" }
Ok "ask refusal"

# 6. Stats
try {
    Invoke-RestMethod -Uri "$BaseUrl/api/stats" -Headers $headers | Out-Null
} catch { Fail "stats: $_" }
Ok "stats"

Write-Host "=== ALL PASSED ===" -ForegroundColor Cyan
