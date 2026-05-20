param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Clean) {
    if (Test-Path ".\build") { Remove-Item ".\build" -Recurse -Force }
    if (Test-Path ".\dist") { Remove-Item ".\dist" -Recurse -Force }
}

if (!(Test-Path ".\.venv")) {
    python -m venv .venv
}

. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

pyinstaller --noconfirm --clean TextBinder.spec

if (!(Test-Path ".\dist\TextBinder.exe")) {
    throw "Build failed: dist\TextBinder.exe not found"
}

Write-Host ""
Write-Host "Build complete:"
Write-Host "  $PSScriptRoot\dist\TextBinder.exe"
