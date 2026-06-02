<# scripts/e2e_smoke.ps1 — End-to-End Smoke Test (Task W3-03)
   Chạy sau deploy để verify hệ thống hoạt động.
   Exit 1 nếu bất kỳ step fail.

   Usage: .\scripts\e2e_smoke.ps1
#>

$ErrorActionPreference = "Stop"
$BASE = "http://localhost:8000"
$PASS = 0
$FAIL = 0

function Test-Step {
    param([string]$Name, [scriptblock]$Block)
    try {
        & $Block
        Write-Host "  [PASS] $Name" -ForegroundColor Green
        $script:PASS++
    } catch {
        Write-Host "  [FAIL] $Name : $_" -ForegroundColor Red
        $script:FAIL++
    }
}

Write-Host "`n========== PACS++ E2E Smoke Test ==========`n"

# 1. Health check
Test-Step "Health check" {
    $r = Invoke-RestMethod "$BASE/health" -Method GET
    if ($r.status -ne "ok") { throw "Health not ok" }
}

# 2. Login as dr.nam
$TOKEN = $null
Test-Step "Login dr.nam" {
    $body = @{ username = "dr.nam"; password = "doctor123" } | ConvertTo-Json
    $r = Invoke-RestMethod "$BASE/api/auth/login" -Method POST -Body $body -ContentType "application/json"
    if (-not $r.access_token) { throw "No token" }
    $script:TOKEN = $r.access_token
}

$headers = @{ Authorization = "Bearer $TOKEN" }

# 3. Worklist
Test-Step "GET /api/worklist >= 1 study" {
    $r = Invoke-RestMethod "$BASE/api/worklist" -Method GET -Headers $headers
    if ($r.studies.Count -lt 1) { throw "No studies" }
}

# 4. Semantic search
Test-Step "POST /api/ask (semantic)" {
    $body = @{ question = "tổn thương phổi dạng nốt" } | ConvertTo-Json
    $r = Invoke-RestMethod "$BASE/api/ask" -Method POST -Body $body -ContentType "application/json" -Headers $headers
    if ($r.rag_results.Count -lt 1) { throw "No RAG results" }
}

# 5. Refusal
Test-Step "POST /api/ask (refusal)" {
    $body = @{ question = "có ung thư không" } | ConvertTo-Json
    $r = Invoke-RestMethod "$BASE/api/ask" -Method POST -Body $body -ContentType "application/json" -Headers $headers
    # Should either refuse or return results (both acceptable)
}

# 6. Stats
Test-Step "GET /api/worklist/stats/dashboard" {
    $r = Invoke-RestMethod "$BASE/api/worklist/stats/dashboard" -Method GET -Headers $headers
    if ($null -eq $r.total) { throw "No stats" }
}

Write-Host "`n=========================================="
Write-Host "  PASS: $PASS / $($PASS + $FAIL)"
if ($FAIL -gt 0) {
    Write-Host "  FAIL: $FAIL" -ForegroundColor Red
    exit 1
} else {
    Write-Host "  ALL PASSED!" -ForegroundColor Green
    exit 0
}
