# Run the learning workbench locally in watch mode (Windows PowerShell / openidea terminal).
# Usage:  .\run-workbench.ps1
#         .\run-workbench.ps1 -SkipPull
#         .\run-workbench.ps1 -Port 8080
#
# Watch mode: start it once and leave it running.
#   - check the remote branch HEAD every 5 seconds (git ls-remote, no pull);
#     only when a new commit appears does it pull + rebuild, otherwise idle
#   - rebuild automatically when local source files change
#   - the HTTP server keeps running; just refresh the browser
# Stop everything with Ctrl+C.
param(
    [switch]$SkipPull,
    [int]$Port = 8000,
    [int]$PullIntervalSeconds = 5
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Write-Stamp([string]$Message, [string]$Color = "Cyan") {
    Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $Message" -ForegroundColor $Color
}

function Invoke-Pull {
    $before = (git rev-parse HEAD 2>$null)
    git pull --ff-only --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "git pull failed (local changes or diverged branch). Continuing with local files."
        return $false
    }
    $after = (git rev-parse HEAD 2>$null)
    return ($before -ne $after)
}

# Remote HEAD of the current branch, without fetching/pulling anything.
function Get-RemoteHead([string]$Branch) {
    $line = git ls-remote origin "refs/heads/$Branch" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $line) { return $null }
    return (($line -split '\s+')[0])
}

function Invoke-Build {
    Write-Stamp "Building workbench..."
    uv run --with pygments python -m app.workbench --data docs/workbench/progress.json --output docs/workbench/index.html
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Build failed; keeping the previous output. Fix the error and save again to retry."
        return $false
    }
    Write-Stamp "Build done. Refresh the browser to see the latest." "Green"
    return $true
}

# Snapshot of source files that affect the build (generated HTML/JSON excluded,
# so a rebuild never triggers itself).
function Get-SourceSnapshot {
    $files = @()
    $files += Get-ChildItem docs -Recurse -File -Filter *.md -ErrorAction SilentlyContinue
    $files += Get-ChildItem docs/workbench/mindmap -Recurse -File -ErrorAction SilentlyContinue
    $files += Get-Item docs/workbench/progress.json -ErrorAction SilentlyContinue
    $files += Get-ChildItem app/workbench -File -Filter *.py -ErrorAction SilentlyContinue
    $files += Get-ChildItem examples -Recurse -File -Filter *.py -ErrorAction SilentlyContinue
    $parts = foreach ($f in $files) {
        if (-not $f) { continue }
        "$($f.FullName)|$($f.Length)|$($f.LastWriteTimeUtc.Ticks)"
    }
    return ($parts -join "`n")
}

if (-not $SkipPull) {
    Write-Stamp "Pulling latest changes..."
    [void](Invoke-Pull)
}
[void](Invoke-Build)
$snapshot = Get-SourceSnapshot
$branch = (git branch --show-current)
if (-not $branch) { $branch = "dev" }
$lastRemote = Get-RemoteHead $branch

# Start the HTTP server as a child process so this script can keep watching.
# Resolve the venv python directly so Ctrl+C cleanup kills the real server.
$python = (uv run python -c "import sys; print(sys.executable)").Trim()
$server = Start-Process -FilePath $python `
    -ArgumentList @("-m", "http.server", "$Port", "-d", "docs/workbench") `
    -NoNewWindow -PassThru

Write-Host ""
Write-Host "Workbench: http://127.0.0.1:$Port/" -ForegroundColor Green
Write-Host "Watch mode on: checking remote $branch every $PullIntervalSeconds s; pull + rebuild only on new commits." -ForegroundColor DarkGray
Write-Host "Just refresh the browser. Press Ctrl+C to stop." -ForegroundColor DarkGray

$lastPull = Get-Date
try {
    while ($true) {
        Start-Sleep -Seconds 2

        if ($server.HasExited) {
            throw "HTTP server exited unexpectedly (port $Port already in use?)."
        }

        $changed = $false

        if (-not $SkipPull -and ((Get-Date) - $lastPull).TotalSeconds -ge $PullIntervalSeconds) {
            $lastPull = Get-Date
            $remote = Get-RemoteHead $branch
            if ($remote -and $remote -ne $lastRemote) {
                $lastRemote = $remote
                Write-Stamp "New commit on remote $branch, pulling..."
                [void](Invoke-Pull)
                $changed = $true
            }
            # No new remote commit: do nothing, stay idle.
        }

        $current = Get-SourceSnapshot
        if ($current -ne $snapshot) {
            # Debounce: wait until writes settle (editor save / pull checkout).
            Start-Sleep -Seconds 1
            $settled = Get-SourceSnapshot
            while ($settled -ne $current) {
                $current = $settled
                Start-Sleep -Seconds 1
                $settled = Get-SourceSnapshot
            }
            Write-Stamp "Source files changed."
            $changed = $true
        }

        if ($changed) {
            [void](Invoke-Build)
            $snapshot = Get-SourceSnapshot
        }
    }
}
finally {
    if ($server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
    }
    Write-Host "Stopped." -ForegroundColor DarkGray
}
