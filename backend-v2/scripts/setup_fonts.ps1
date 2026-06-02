# setup_fonts.ps1 — Download DejaVu Sans fonts for Vietnamese PDF support
$ErrorActionPreference = "Stop"

$fontsDir = Join-Path $PSScriptRoot "..\fonts"
$url = "https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/dejavu-fonts-ttf-2.37.zip"
$zipPath = Join-Path $fontsDir "dejavu.zip"

# Create fonts directory
New-Item -ItemType Directory -Force -Path $fontsDir | Out-Null

Write-Host "Downloading DejaVu fonts..." -ForegroundColor Cyan
Invoke-WebRequest -Uri $url -OutFile $zipPath

Write-Host "Extracting fonts..." -ForegroundColor Cyan
Expand-Archive -Path $zipPath -DestinationPath $fontsDir -Force

# Move TTF files from subdirectory to fonts root
$ttfFiles = Get-ChildItem -Path $fontsDir -Recurse -Filter "*.ttf"
foreach ($file in $ttfFiles) {
    $dest = Join-Path $fontsDir $file.Name
    if ($file.FullName -ne $dest) {
        Move-Item -Path $file.FullName -Destination $dest -Force
    }
}

# Cleanup
Remove-Item -Path $zipPath -Force -ErrorAction SilentlyContinue
Remove-Item -Path (Join-Path $fontsDir "dejavu-fonts-ttf-2.37") -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Done! Fonts installed to $fontsDir" -ForegroundColor Green
Write-Host "Files:" -ForegroundColor Yellow
Get-ChildItem -Path $fontsDir -Filter "*.ttf" | ForEach-Object { Write-Host "  - $($_.Name)" }
