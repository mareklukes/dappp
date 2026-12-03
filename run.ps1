# Start DAPPP (Windows PowerShell).
# The first run creates the .venv virtual environment and installs dependencies.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment .venv ..."
    py -3 -m venv .venv
}

$python = ".\.venv\Scripts\python.exe"
& $python -c "import sys; sys.exit(sys.version_info < (3, 11))"
if ($LASTEXITCODE -ne 0) {
    Write-Host "DAPPP needs Python 3.11 or newer."
    exit 1
}

$marker = ".venv\.installed"
if (-not (Test-Path $marker) -or (Get-Item "requirements.txt").LastWriteTime -gt (Get-Item $marker).LastWriteTime) {
    Write-Host "Installing dependencies ..."
    & $python -m pip install --quiet --upgrade pip
    & $python -m pip install --quiet -r requirements.txt
    New-Item -ItemType File -Force $marker | Out-Null
}

& $python -m dappp @args
