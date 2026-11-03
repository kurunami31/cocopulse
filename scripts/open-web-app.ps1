<#
.SYNOPSIS
    Start the CocoPulse Analytics web app and open it in the browser.

.DESCRIPTION
    Prepares and runs the local Django development server.

      1. finds Python (py -3, then python)
      2. installs missing packages from cocopulse-web/requirements.txt
      3. applies migrations, and seeds the demo data on a fresh database
      4. starts the server and opens the browser
      5. prints the demo logins

    Press Ctrl+C in this window to stop the server.

.PARAMETER Port
    Port to serve on. Default 8000.

.PARAMETER NoBrowser
    Start the server without opening a browser.

.PARAMETER Lan
    Bind to 0.0.0.0 instead of 127.0.0.1 so a phone on the same Wi-Fi can reach it.
    Windows Firewall may ask for permission the first time.

.PARAMETER Setup
    Force migrate + seed_demo even when the database already exists.

.EXAMPLE
    .\scripts\open-web-app.ps1
    .\scripts\open-web-app.ps1 -Port 8001 -NoBrowser
    .\scripts\open-web-app.ps1 -Lan
    .\scripts\open-web-app.ps1 -Setup

.NOTES
    Django 6.1 always uses the cached template loader, so edits to files under
    cocopulse-web/templates need a restart. Edits to .py files reload by themselves.
#>
[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$NoBrowser,
    [switch]$Lan,
    [switch]$Setup
)

$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'

$root = Split-Path -Parent $PSScriptRoot
$web = Join-Path $root 'cocopulse-web'
$db = Join-Path $web 'db.sqlite3'
$manage = Join-Path $web 'manage.py'

function Write-Step($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Write-Warn($text) { Write-Host "!!  $text" -ForegroundColor Yellow }

# ---------------------------------------------------------------- sanity checks
if (-not (Test-Path $manage)) {
    throw "manage.py not found at $manage. Run this script from the repository."
}

$python = $null
$pyArgs = @()
foreach ($candidate in @('py', 'python')) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        $probe = if ($candidate -eq 'py') { @('-3', '--version') } else { @('--version') }
        if ((& $candidate @probe 2>&1) -match 'Python 3') {
            $python = $candidate
            if ($candidate -eq 'py') { $pyArgs = @('-3') }
            break
        }
    }
}
if (-not $python) {
    throw "Python 3 was not found on PATH. Install it from https://www.python.org/downloads/ and try again."
}
Write-Step "Python: $(& $python @pyArgs --version 2>&1)"

$listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    Write-Warn "Port $Port is already in use by process $($listener.OwningProcess -join ', ')."
    Write-Warn "The app may already be running at http://127.0.0.1:$Port/ - or start this script with -Port 8001."
    exit 1
}

# ---------------------------------------------------------------- dependencies
Write-Step 'Checking packages'
Push-Location $web
try {
    & $python @pyArgs -c 'import django, pandas, openpyxl, reportlab' 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Warn 'Missing packages. Installing from requirements.txt (this may take a minute).'
        & $python @pyArgs -m pip install --disable-pip-version-check -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'pip install failed.' }
    } else {
        Write-Host '    django, pandas, openpyxl and reportlab are present.'
    }

    # ------------------------------------------------------------ database
    $fresh = -not (Test-Path $db)
    Write-Step 'Applying migrations'
    & $python @pyArgs manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'migrate failed.' }

    if ($Setup -or $fresh) {
        Write-Step 'Seeding demo data'
        & $python @pyArgs manage.py seed_demo
        if ($LASTEXITCODE -ne 0) { Write-Warn 'seed_demo did not finish cleanly; the app will start with whatever data exists.' }
    }

    # ------------------------------------------------------------ serve
    $bind = if ($Lan) { '0.0.0.0' } else { '127.0.0.1' }
    $url = "http://127.0.0.1:$Port/"

    Write-Host ''
    Write-Host '  CocoPulse Analytics' -ForegroundColor Green
    Write-Host "  Local      $url"
    if ($Lan) {
        $ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object { $_.IPAddress -notlike '127.*' -and $_.PrefixOrigin -ne 'WellKnown' } |
            Select-Object -First 1).IPAddress
        if ($ip) { Write-Host "  On a phone http://${ip}:$Port/   (same Wi-Fi)" }
    }
    Write-Host ''
    Write-Host '  Sign in with any of these demo accounts:'
    Write-Host '    admin     / admin123      citywide view'
    Write-Host '    officer   / officer123    Badas Coconut Farmers'
    Write-Host '    officer2  / officer123    Dahican coop'
    Write-Host '    agency    / agency123     agency, read only'
    Write-Host ''
    Write-Host '  Press Ctrl+C to stop.' -ForegroundColor DarkGray
    Write-Host ''

    if (-not $NoBrowser) {
        Start-Job -ScriptBlock {
            param($target)
            Start-Sleep -Seconds 3
            Start-Process $target
        } -ArgumentList $url | Out-Null
    }

    & $python @pyArgs manage.py runserver "${bind}:$Port"
} finally {
    Pop-Location
}
