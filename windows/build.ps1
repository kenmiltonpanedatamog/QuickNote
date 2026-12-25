# Build standalone QuickNote.exe for Windows using PyInstaller.
# Run from PowerShell on Windows:  .\windows\build.ps1

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$SvgPath = Join-Path $RepoRoot "assets\quicknote.svg"
$IcoPath = Join-Path $ScriptDir "quicknote.ico"
$EntryScript = Join-Path $ScriptDir "quicknote_win.py"

if (-not (Test-Path $EntryScript)) {
    throw "Entry script not found: $EntryScript"
}
if (-not (Test-Path $IcoPath)) {
    throw "Icon file not found: $IcoPath"
}
if (-not (Test-Path $SvgPath)) {
    throw "SVG logo not found: $SvgPath"
}

Write-Host "==> Building QuickNote.exe with PyInstaller..." -ForegroundColor Cyan

Push-Location $ScriptDir
try {
    python -m PyInstaller `
        --noconfirm `
        --clean `
        --onefile `
        --windowed `
        --name QuickNote `
        --icon "$IcoPath" `
        --add-data "$SvgPath;assets" `
        --add-data "$IcoPath;." `
        --hidden-import PySide6.QtSvg `
        "$EntryScript"

    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller exited with code $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}

$ExePath = Join-Path $ScriptDir "dist\QuickNote.exe"
if (-not (Test-Path $ExePath)) {
    throw "Expected output executable not found: $ExePath"
}

$SizeMB = [Math]::Round((Get-Item $ExePath).Length / 1MB, 1)
Write-Host ""
Write-Host "✅ Build complete: $ExePath ($SizeMB MB)" -ForegroundColor Green
