# PASADHI Windows Authenticode Code-Signing Helper
# Signs Windows .exe binaries with a trusted Code Signing Certificate (OV/EV/HSM)
# using Microsoft signtool.exe + RFC 3161 SHA-256 timestamping.
#
# Usage (never commit PFX files or passwords to git):
#   $env:PASADHI_SIGN_PFX      = "C:\secure\pasadhi-codesign.pfx"
#   $env:PASADHI_SIGN_PASSWORD = "<certificate-password>"
#   .\scripts\sign_windows.ps1 -TargetDir "dist\PASADHI-1.1.0-windows-x64"

param(
    [Parameter(Mandatory = $true)]
    [string]$TargetDir,
    [string]$TimestampUrl = 'http://timestamp.digicert.com'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if (-not (Test-Path $TargetDir)) {
    throw "Target directory not found: $TargetDir"
}

$signtool = Get-Command signtool.exe -ErrorAction SilentlyContinue
if (-not $signtool) {
    $kitRoot = 'C:\Program Files (x86)\Windows Kits\10\bin'
    if (Test-Path $kitRoot) {
        $found = Get-ChildItem -Path $kitRoot -Recurse -Filter 'signtool.exe' -ErrorAction SilentlyContinue |
                 Where-Object { $_.FullName -match '\\x64\\' } |
                 Sort-Object FullName -Descending |
                 Select-Object -First 1
        if ($found) { $signtool = $found.FullName }
    }
} else {
    $signtool = $signtool.Source
}
if (-not $signtool) {
    throw "signtool.exe not found. Install Windows 10/11 SDK or use SignPath.io / Microsoft Trusted Signing in GitHub Actions."
}

$pfx = $env:PASADHI_SIGN_PFX
$pwd = $env:PASADHI_SIGN_PASSWORD
$thumb = $env:PASADHI_SIGN_THUMBPRINT

if (-not $pfx -and -not $thumb) {
    throw "Set PASADHI_SIGN_PFX (+ PASADHI_SIGN_PASSWORD) or PASADHI_SIGN_THUMBPRINT (for USB HSM / Windows Cert Store)."
}

$exes = Get-ChildItem -Path $TargetDir -Recurse -Filter '*.exe'
if (-not $exes) {
    Write-Host "No .exe files found in $TargetDir"
    exit 0
}

foreach ($exe in $exes) {
    Write-Host "Signing $($exe.Name)..." -ForegroundColor Cyan
    $args = @('sign', '/fd', 'SHA256', '/tr', $TimestampUrl, '/td', 'SHA256')
    if ($thumb) {
        $args += @('/sha1', $thumb)
    } else {
        $args += @('/f', $pfx)
        if ($pwd) { $args += @('/p', $pwd) }
    }
    $args += $exe.FullName
    & $signtool @args
    if ($LASTEXITCODE -ne 0) { throw "signtool failed on $($exe.FullName)" }
    & $signtool verify /pa /v $exe.FullName | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Signature verification failed on $($exe.FullName)" }
    Write-Host "  [ok] Verified Authenticode signature: $($exe.Name)" -ForegroundColor Green
}
