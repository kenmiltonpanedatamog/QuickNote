# Uninstall QuickNote from Windows.
# Your saved Markdown notes are never deleted.
# Usage:
#   .\windows\uninstall.ps1
#   .\windows\uninstall.ps1 -RemoveConfig   # also delete %APPDATA%\QuickNote\config.ini

param(
    [switch]$RemoveConfig
)

$ErrorActionPreference = "Stop"

$AppName = "QuickNote"
$InstallDir = Join-Path $env:LOCALAPPDATA "QuickNote"
$ConfigDir = Join-Path $env:APPDATA "QuickNote"
$ShortcutPath = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\QuickNote.lnk"
$RunKeyPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"

Write-Host "==> Uninstalling $AppName..." -ForegroundColor Cyan

# 1. Stop any running instance
$InstalledExe = Join-Path $InstallDir "QuickNote.exe"
if (Test-Path $InstalledExe) {
    try { & $InstalledExe --quit 2>$null | Out-Null } catch {}
    Start-Sleep -Milliseconds 300
}
$VenvPythonW = Join-Path $InstallDir ".venv\Scripts\pythonw.exe"
$InstalledScript = Join-Path $InstallDir "quicknote_win.py"
if ((Test-Path $VenvPythonW) -and (Test-Path $InstalledScript)) {
    try { & $VenvPythonW $InstalledScript --quit 2>$null | Out-Null } catch {}
    Start-Sleep -Milliseconds 300
}
Get-Process -Name "QuickNote" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# 2. Remove Startup registry value
if (Get-ItemProperty -Path $RunKeyPath -Name $AppName -ErrorAction SilentlyContinue) {
    Remove-ItemProperty -Path $RunKeyPath -Name $AppName -ErrorAction SilentlyContinue
    Write-Host "    Removed Launch at Sign-in entry"
}

# 3. Remove Start Menu shortcut
if (Test-Path $ShortcutPath) {
    Remove-Item -Path $ShortcutPath -Force
    Write-Host "    Removed Start Menu shortcut"
}

# 4. Remove application files
if (Test-Path $InstallDir) {
    Remove-Item -Path $InstallDir -Recurse -Force
    Write-Host "    Removed $InstallDir"
}

# 5. Optionally remove config
if ($RemoveConfig -and (Test-Path $ConfigDir)) {
    Remove-Item -Path $ConfigDir -Recurse -Force
    Write-Host "    Removed config directory $ConfigDir"
}
elseif (Test-Path $ConfigDir) {
    Write-Host "    Kept config directory $ConfigDir (pass -RemoveConfig to remove)"
}

Write-Host ""
Write-Host "QuickNote uninstalled. Your saved notes were left untouched." -ForegroundColor Green
