# Run the learning workbench locally (Windows PowerShell / openidea terminal).
# Usage:  .\run-workbench.ps1
#         .\run-workbench.ps1 -SkipPull
#         .\run-workbench.ps1 -Port 8080
# Stop the server with Ctrl+C.
param(
    [switch]$SkipPull,
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not $SkipPull) {
    Write-Host "Pulling latest changes..." -ForegroundColor Cyan
    git pull --ff-only
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "git pull failed (local changes or diverged branch). Continuing with local files."
    }
}

Write-Host "Building workbench..." -ForegroundColor Cyan
uv run --with pygments python -m app.workbench --data docs/workbench/progress.json --output docs/workbench/index.html
if ($LASTEXITCODE -ne 0) {
    throw "Workbench build failed."
}

Write-Host ""
Write-Host "Workbench: http://127.0.0.1:$Port/" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop." -ForegroundColor DarkGray
uv run python -m http.server $Port -d docs/workbench
