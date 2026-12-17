# PACS-mini: Stop Backend (:8000), Chatbot (:8001), and Frontend (:4173/:5173) processes
# Usage:  powershell -ExecutionPolicy Bypass -File .\stop-all.ps1

foreach ($port in 8000, 8001, 4173, 5173) {
    Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue | ForEach-Object {
        Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
        Write-Host "Stopped process $($_.OwningProcess) on port $port" -ForegroundColor Yellow
    }
}
