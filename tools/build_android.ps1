<#
.SYNOPSIS
    UNBOUND — One-Command Android APK Export & Live USB Install (Infinix GT 30 Pro)
.DESCRIPTION
    Exports a signed arm64-v8a Vulkan Mobile APK using Godot 4.7 and automatically
    installs + launches it on a USB-connected Android device via adb if detected.
#>
param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$GameDir = Join-Path $RepoRoot "game"
$BuildDir = Join-Path $RepoRoot "build"
$ApkPath = Join-Path $BuildDir "Unbound_Phase1_Debug.apk"

New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null

Write-Host "[UNBOUND] Exporting Android arm64-v8a Debug APK via Godot 4.7..." -ForegroundColor Cyan
& godot --headless --path $GameDir --export-debug "Android" $ApkPath
if ($LASTEXITCODE -ne 0 -or !(Test-Path $ApkPath)) {
    throw "Godot Android export failed (exit code $LASTEXITCODE)."
}

$SizeMB = [math]::Round((Get-Item $ApkPath).Length / 1MB, 2)
Write-Host "[UNBOUND] APK built successfully: $ApkPath ($SizeMB MB)" -ForegroundColor Green

if ($SkipInstall) {
    exit 0
}

$Devices = (& adb devices) -split "`n" | Where-Object { $_ -match "\tdevice$" }
if ($Devices.Count -eq 0) {
    Write-Host "[UNBOUND] No USB Android device detected yet." -ForegroundColor Yellow
    Write-Host "          Plug in your Infinix GT 30 Pro with USB Debugging enabled, then run:" -ForegroundColor Yellow
    Write-Host "          adb install -r `"$ApkPath`"" -ForegroundColor White
    exit 0
}

Write-Host "[UNBOUND] Installing onto connected Android device via adb..." -ForegroundColor Cyan
& adb install -r $ApkPath
if ($LASTEXITCODE -ne 0) {
    throw "adb install failed."
}

Write-Host "[UNBOUND] Launching UNBOUND on device..." -ForegroundColor Green
& adb shell monkey -p com.gregkym.unbound -c android.intent.category.LAUNCHER 1
