# Install QuickNote on Windows.
# Usage:
#   .\windows\install.ps1              # installs & enables Launch at Sign-in
#   .\windows\install.ps1 -NoStartup   # installs without adding Startup entry

param(
    [switch]$NoStartup
)

$ErrorActionPreference = "Stop"

$AppName = "QuickNote"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir

$InstallDir = Join-Path $env:LOCALAPPDATA "QuickNote"
$ConfigDir = Join-Path $env:APPDATA "QuickNote"
$ConfigPath = Join-Path $ConfigDir "config.ini"
$NotesDir = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "QuickNotes"
$StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$ShortcutPath = Join-Path $StartMenuDir "QuickNote.lnk"
$RunKeyPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"

Write-Host "==> Installing $AppName..." -ForegroundColor Cyan

# Ensure target folders exist
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
New-Item -ItemType Directory -Force -Path $NotesDir | Out-Null
New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null

# Stop any running instance cleanly before replacing files
$ExistingExe = Join-Path $InstallDir "QuickNote.exe"
if (Test-Path $ExistingExe) {
    try { & $ExistingExe --quit 2>$null | Out-Null } catch {}
    Start-Sleep -Milliseconds 300
}
Get-Process -Name "QuickNote" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# Detect prebuilt QuickNote.exe (next to script or in dist/)
$PrebuiltCandidates = @(
    (Join-Path $ScriptDir "QuickNote.exe"),
    (Join-Path $ScriptDir "dist\QuickNote.exe")
)
$PrebuiltExe = $PrebuiltCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

$TargetPath = ""
$TargetArgs = "--tray"
$IconLocation = ""

if ($PrebuiltExe) {
    Write-Host "    Installing standalone executable from $PrebuiltExe"
    $DestExe = Join-Path $InstallDir "QuickNote.exe"
    Copy-Item -Path $PrebuiltExe -Destination $DestExe -Force
    $TargetPath = $DestExe
    $IconLocation = "$DestExe,0"
}
else {
    Write-Host "    No prebuilt QuickNote.exe found; installing from source with Python venv..."
    $PythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $PythonCmd) {
        $PythonCmd = Get-Command py -ErrorAction SilentlyContinue
    }
    if (-not $PythonCmd) {
        throw "Python 3.10+ is required for source installation. Install Python or download the prebuilt QuickNote.exe."
    }

    # Copy app files
    $AssetsDest = Join-Path $InstallDir "assets"
    New-Item -ItemType Directory -Force -Path $AssetsDest | Out-Null
    foreach ($file in @("core.py", "win32_integration.py", "quicknote_win.py", "quicknote.ico", "requirements.txt")) {
        $src = Join-Path $ScriptDir $file
        if (Test-Path $src) {
            Copy-Item -Path $src -Destination (Join-Path $InstallDir $file) -Force
        }
    }
    $SvgSrc = Join-Path $RepoRoot "assets\quicknote.svg"
    if (Test-Path $SvgSrc) {
        Copy-Item -Path $SvgSrc -Destination (Join-Path $AssetsDest "quicknote.svg") -Force
    }

    # Create venv & install PySide6
    $VenvDir = Join-Path $InstallDir ".venv"
    if (-not (Test-Path $VenvDir)) {
        & $PythonCmd.Source -m venv $VenvDir
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create virtual environment at $VenvDir"
        }
    }
    $VenvPython = Join-Path $VenvDir "Scripts\python.exe"
    $VenvPythonW = Join-Path $VenvDir "Scripts\pythonw.exe"
    & $VenvPython -m pip install --upgrade pip --quiet
    & $VenvPython -m pip install -r (Join-Path $InstallDir "requirements.txt") --quiet
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install Python dependencies (PySide6)."
    }

    $Launcher = if (Test-Path $VenvPythonW) { $VenvPythonW } else { $VenvPython }
    $InstalledScript = Join-Path $InstallDir "quicknote_win.py"
    $InstalledIco = Join-Path $InstallDir "quicknote.ico"
    $TargetPath = $Launcher
    $TargetArgs = "`"$InstalledScript`" --tray"
    $IconLocation = if (Test-Path $InstalledIco) { "$InstalledIco,0" } else { "$Launcher,0" }
}

# Create default config if missing
if (-not (Test-Path $ConfigPath)) {
    @"
[general]
notes_dir = ~/Documents/QuickNotes
close_on_blur = true
notify = true
daily_note = true
hotkey = Ctrl+Space
start_with_windows = $(if ($NoStartup) { "false" } else { "true" })

[appearance]
width = 520
opacity = 0.88
theme = obsidian
"@ | Set-Content -Path $ConfigPath -Encoding UTF8
    Write-Host "    Created default config at $ConfigPath"
}
else {
    Write-Host "    Config already exists at $ConfigPath (keeping)"
}

# Create Start Menu shortcut
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
if ($PrebuiltExe) {
    $Shortcut.Arguments = ""
}
else {
    $Shortcut.Arguments = "`"$(Join-Path $InstallDir 'quicknote_win.py')`""
}
$Shortcut.WorkingDirectory = $InstallDir
$Shortcut.IconLocation = $IconLocation
$Shortcut.Description = "Quick Markdown note capture"
$Shortcut.Save()
Write-Host "    Created Start Menu shortcut: $ShortcutPath"

# Register launch at sign-in unless -NoStartup is passed
$StartupEnabled = $false
if (-not $NoStartup) {
    $RunCmd = "`"$TargetPath`" $TargetArgs"
    Set-ItemProperty -Path $RunKeyPath -Name $AppName -Value $RunCmd
    $StartupEnabled = $true
    Write-Host "    Enabled Launch at Sign-in ($RunKeyPath)"
}
else {
    Remove-ItemProperty -Path $RunKeyPath -Name $AppName -ErrorAction SilentlyContinue
}

# Launch QuickNote in the system tray now
Start-Process -FilePath $TargetPath -ArgumentList $TargetArgs -WorkingDirectory $InstallDir

Write-Host ""
Write-Host "=========================================================" -ForegroundColor Green
Write-Host " QuickNote installed successfully!" -ForegroundColor Green
Write-Host "=========================================================" -ForegroundColor Green
Write-Host "  • App:     $InstallDir"
Write-Host "  • Notes:   $NotesDir"
Write-Host "  • Config:  $ConfigPath"
Write-Host "  • Hotkey:  Ctrl+Space (change anytime in Preferences)"
if ($StartupEnabled) {
    Write-Host "  • Startup: Enabled (runs quietly in system tray)"
}
else {
    Write-Host "  • Startup: Disabled (-NoStartup)"
}
Write-Host ""
Write-Host "QuickNote is now running in your system tray."
Write-Host "=========================================================" -ForegroundColor Green
