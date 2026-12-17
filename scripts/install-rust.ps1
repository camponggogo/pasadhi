[CmdletBinding()]
param(
    [ValidateSet('stable', 'beta', 'nightly')]
    [string]$Toolchain = 'stable'
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Write-InstallStep([string]$Message) {
    Write-Host "[PASADHI Rust] $Message" -ForegroundColor Cyan
}

function Invoke-VerifiedDownload([string]$Uri, [string]$OutFile) {
    $lastError = $null
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            Invoke-WebRequest -Uri $Uri -OutFile $OutFile -UseBasicParsing -TimeoutSec 45
            if ((Test-Path -LiteralPath $OutFile) -and (Get-Item -LiteralPath $OutFile).Length -gt 0) {
                return
            }
            throw "Download returned an empty file: $Uri"
        }
        catch {
            $lastError = $_
            Remove-Item -LiteralPath $OutFile -Force -ErrorAction SilentlyContinue
            if ($attempt -lt 3) {
                Write-InstallStep "Download attempt $attempt failed; retrying in $($attempt * 2) seconds."
                Start-Sleep -Seconds ($attempt * 2)
            }
        }
    }
    throw "Could not download from the official Rust server after 3 attempts. Check proxy/firewall access to static.rust-lang.org and TLS 1.2. Details: $lastError"
}

function Get-RustTarget {
    $arch = $env:PROCESSOR_ARCHITECTURE
    if ($env:PROCESSOR_ARCHITEW6432) { $arch = $env:PROCESSOR_ARCHITEW6432 }
    try {
        $runtimeInfoType = [type]::GetType('System.Runtime.InteropServices.RuntimeInformation, System.Runtime.InteropServices.RuntimeInformation', $false)
        if ($runtimeInfoType) {
            $architectureProperty = $runtimeInfoType.GetProperty('OSArchitecture')
            if ($architectureProperty) { $arch = $architectureProperty.GetValue($null, $null).ToString() }
        }
    }
    catch { }
    switch -Regex ($arch) {
        'X64|AMD64' { return 'x86_64-pc-windows-msvc' }
        'Arm64'     { return 'aarch64-pc-windows-msvc' }
        'X86|X86_32' { return 'i686-pc-windows-msvc' }
        default { throw "Unsupported Windows architecture '$arch'. Install Rust manually from https://rust-lang.org/install/ and select the matching target." }
    }
}

if ($env:OS -ne 'Windows_NT') {
    throw 'This helper is for Windows only.'
}

# Windows PowerShell 5.1 can otherwise negotiate older TLS defaults on some
# Windows 10 images. Preserve existing protocol flags and explicitly enable TLS 1.2.
try {
    $tls12 = [Net.SecurityProtocolType]::Tls12
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor $tls12
}
catch {
    throw "Unable to enable TLS 1.2 for this PowerShell session: $($_.Exception.Message)"
}

$target = Get-RustTarget
$toolchainTarget = "$Toolchain-$target"
$cargoBin = Join-Path $env:USERPROFILE '.cargo\bin'
$rustup = Get-Command rustup.exe -ErrorAction SilentlyContinue
if (-not $rustup -and (Test-Path -LiteralPath (Join-Path $cargoBin 'rustup.exe'))) {
    $rustup = Get-Item -LiteralPath (Join-Path $cargoBin 'rustup.exe')
}

if ($rustup) {
    $rustupPath = $rustup.Source
    if (-not $rustupPath) { $rustupPath = $rustup.FullName }
    Write-InstallStep "Found rustup at $rustupPath; installing the $Toolchain toolchain."
    & $rustupPath toolchain install $toolchainTarget --profile minimal
    if ($LASTEXITCODE -ne 0) {
        throw "Existing rustup could not install '$Toolchain' (exit $LASTEXITCODE). Check proxy/firewall access to static.rust-lang.org; no TLS or certificate checks were disabled."
    }
    & $rustupPath default $toolchainTarget
    if ($LASTEXITCODE -ne 0) { throw "rustup could not set '$Toolchain' as the default toolchain (exit $LASTEXITCODE)." }
}
else {
    $tempDir = Join-Path ([IO.Path]::GetTempPath()) ("pasadhi-rustup-" + [Guid]::NewGuid().ToString('N'))
    $installer = Join-Path $tempDir 'rustup-init.exe'
    $checksumFile = "$installer.sha256"
    New-Item -ItemType Directory -Path $tempDir | Out-Null
    try {
        $baseUri = "https://static.rust-lang.org/rustup/dist/$target/rustup-init.exe"
        Write-InstallStep "Downloading the official rustup installer for $target."
        Invoke-VerifiedDownload $baseUri $installer
        Invoke-VerifiedDownload "$baseUri.sha256" $checksumFile

        $checksumText = Get-Content -LiteralPath $checksumFile -Raw
        if ($checksumText -notmatch '(?i)\b([0-9a-f]{64})\b') {
            throw 'The official SHA-256 sidecar was not in the expected format; refusing to run the installer.'
        }
        $expectedHash = $Matches[1].ToLowerInvariant()
        $actualHash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actualHash -ne $expectedHash) {
            throw 'rustup-init.exe SHA-256 verification failed; refusing to run the installer.'
        }

        Write-InstallStep 'SHA-256 verified; installing Rust for the current user (no administrator rights required).'
        & $installer -y --profile minimal --default-toolchain $Toolchain --default-host $target
        if ($LASTEXITCODE -ne 0) {
            throw "rustup-init failed with exit code $LASTEXITCODE. See the Windows Rust troubleshooting notes for Smart App Control, proxy, and build-tools checks."
        }
    }
    finally {
        Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# rustup updates the persistent PATH, but this PowerShell process may still have
# its old environment. Add Cargo's user bin only for this verification step.
if (Test-Path -LiteralPath $cargoBin) {
    $env:Path = "$cargoBin;$env:Path"
}
$rustc = Get-Command rustc.exe -ErrorAction SilentlyContinue
$cargo = Get-Command cargo.exe -ErrorAction SilentlyContinue
if (-not $rustc -or -not $cargo) {
    throw "Rust was installed but rustc/cargo are not visible yet. Open a new terminal and check '$cargoBin'; if missing, review the troubleshooting guide."
}

& $rustc.Source --version
if ($LASTEXITCODE -ne 0) { throw 'rustc could not start. On Windows 11, Smart App Control may block unsigned Rust toolchain binaries; see the troubleshooting guide.' }
& $cargo.Source --version
if ($LASTEXITCODE -ne 0) { throw 'cargo could not start. Check Windows application-control logs and the troubleshooting guide.' }
Write-InstallStep 'Rust toolchain is ready.'
