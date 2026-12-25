# Run the learning workbench locally in watch mode (Windows PowerShell / openidea terminal).
# Usage:  .\run-workbench.ps1
#         .\run-workbench.ps1 -SkipPull
#         .\run-workbench.ps1 -Port 8080
#
# Watch mode: start it once and leave it running.
#   - check the remote branch HEAD every 5 seconds (git ls-remote, no pull);
#     only when a new commit appears does it sync + rebuild, otherwise idle
#   - sync is remote-first: local changes (e.g. generated HTML from a local
#     build) are discarded and the branch is reset to origin/<branch>, so a
#     dirty working tree can never block updates. Do not keep uncommitted
#     work you care about in this clone while the script runs.
#   - GitHub connection failures are retried 5 times before giving up
#     for this round (the watch loop keeps trying on later rounds)
#   - rebuild automatically when local source files change
#   - the HTTP server keeps running; just refresh the browser
# Stop everything with Ctrl+C.
param(
    [switch]$SkipPull,
    [int]$Port = 8000,
    [int]$PullIntervalSeconds = 5
)

$ErrorActionPreference = "Stop"
# Native commands (git) writing to stderr must not become terminating
# NativeCommandError records; failures are handled via $LASTEXITCODE.
if (Get-Variable PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue) {
    $PSNativeCommandUseErrorActionPreference = $false
}
Set-Location $PSScriptRoot

function Write-Stamp([string]$Message, [string]$Color = "Cyan") {
    Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $Message" -ForegroundColor $Color
}

# Remote-first sync: fetch (retrying 5 times when GitHub is unreachable),
# then reset hard to origin/<branch>, discarding local changes (generated
# files from local builds included) so they can never block the update.
function Invoke-Pull([string]$Branch) {
    $ErrorActionPreference = "Continue"
    $before = (git rev-parse HEAD 2>$null)
    $fetched = $false
    for ($i = 1; $i -le 5; $i++) {
        git fetch origin $Branch --quiet 2>$null
        if ($LASTEXITCODE -eq 0) { $fetched = $true; break }
        if ($i -lt 5) {
            Start-Sleep -Seconds 3
        }
    }
    if (-not $fetched) {
        return $false
    }
    git reset --hard "origin/$Branch" --quiet 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "git reset to origin/$Branch failed. Continuing with local files."
        return $false
    }
    $after = (git rev-parse HEAD 2>$null)
    return ($before -ne $after)
}

# Remote HEAD of the current branch, without fetching/pulling anything.
# Retries 5 times when GitHub is unreachable.
function Get-RemoteHead([string]$Branch) {
    $ErrorActionPreference = "Continue"
    $attempts = 5
    for ($i = 1; $i -le $attempts; $i++) {
        $line = git ls-remote origin "refs/heads/$Branch" 2>$null
        if ($LASTEXITCODE -eq 0 -and $line) {
            return (($line -split '\s+')[0])
        }
        if ($i -lt $attempts) { Start-Sleep -Seconds 3 }
    }
    return $null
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

$branch = (git branch --show-current 2>$null)
if (-not $branch) { $branch = "dev" }

if (-not $SkipPull) {
    Write-Stamp "Syncing to remote $branch (local changes will be discarded)..."
    [void](Invoke-Pull $branch)
}
[void](Invoke-Build)
$snapshot = Get-SourceSnapshot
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
                Write-Stamp "New commit on remote $branch, syncing (local changes discarded)..."
                [void](Invoke-Pull $branch)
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
