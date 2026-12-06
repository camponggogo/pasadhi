# PASADHI v1.1.0 Full-Stack One-Line Installer for Windows (x64 / ARM64)
# Installs Git, Python 3.12, Rust, C++20 (LLVM-MinGW UCRT), Go >= 1.25, Python libs,
# clones PASADHI (sparse checkout skipping ~1.3 GB legacy archives), compiles
# Rust pasadhi-core + C++20 pasadhi-kernel + Go pasadhi-pqc, runs self-tests,
# and creates ready-to-run GUI & CLI launchers.
#
# One-liner (Windows PowerShell 5.1 / 7+):
#   irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex
#
# Optional environment variables before running:
#   $env:PASADHI_DIR         = "$HOME\pasadhi"
#   $env:PASADHI_REF         = "main"
#   $env:PASADHI_WITH_DOCKER = "1"   # also install Docker Desktop for Offline AI VPS
#   $env:PASADHI_LAUNCH      = "1"   # auto-launch PASADHI Work after install

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallDir = if ($env:PASADHI_DIR) { $env:PASADHI_DIR } else { Join-Path $HOME 'pasadhi' }
$GitRef     = if ($env:PASADHI_REF) { $env:PASADHI_REF } else { 'main' }
$WithDocker = ($env:PASADHI_WITH_DOCKER -eq '1')
$Launch     = ($env:PASADHI_LAUNCH -eq '1')
$GoMinMinor = 25

if ($GitRef -notmatch '^[A-Za-z0-9._/-]{1,80}$') {
    throw "Invalid PASADHI_REF: $GitRef"
}

function Write-Step([string]$Msg) {
    Write-Host ""
    Write-Host "==> $Msg" -ForegroundColor Cyan
}

function Refresh-SessionPath {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user    = [Environment]::GetEnvironmentVariable('Path', 'User')
    $extra   = @(
        (Join-Path $HOME '.cargo\bin'),
        'C:\Program Files\Go\bin',
        'C:\Program Files\Git\cmd'
    )
    $parts = @()
    foreach ($chunk in @($machine, $user, ($extra -join ';'))) {
        if ($chunk) {
            foreach ($p in ($chunk -split ';')) {
                $t = $p.Trim()
                if ($t -and ($parts -notcontains $t)) { $parts += $t }
            }
        }
    }
    $env:Path = $parts -join ';'
}

function Ensure-WingetPackage([string]$CmdName, [string]$WingetId, [string]$Label, [switch]$ForceInstall) {
    Refresh-SessionPath
    if (-not $ForceInstall -and $CmdName -and (Get-Command $CmdName -ErrorAction SilentlyContinue)) {
        Write-Host "  [ok] $Label already installed ($((Get-Command $CmdName).Source))" -ForegroundColor Green
        return
    }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "winget is required to auto-install $Label ($WingetId). Install 'App Installer' from Microsoft Store or install $Label manually."
    }
    Write-Host "  [install] $Label via winget ($WingetId)..." -ForegroundColor Yellow
    winget install --id $WingetId --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne -1978335189) {
        throw "winget install failed for $WingetId (exit $LASTEXITCODE)"
    }
    Refresh-SessionPath
}

function Test-GoVersionOk {
    Refresh-SessionPath
    $goCmd = Get-Command go -ErrorAction SilentlyContinue
    if (-not $goCmd) { return $false }
    $out = & $goCmd.Source version 2>$null
    if ($out -match 'go(\d+)\.(\d+)') {
        $maj = [int]$Matches[1]
        $min = [int]$Matches[2]
        if ($maj -gt 1 -or ($maj -eq 1 -and $min -ge $GoMinMinor)) {
            Write-Host "  [ok] Go already installed ($out)" -ForegroundColor Green
            return $true
        }
        Write-Host "  [upgrade] Found $out, but PASADHI PQC requires Go >= 1.$GoMinMinor" -ForegroundColor Yellow
    }
    return $false
}

function Find-Python312 {
    Refresh-SessionPath
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $probe = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $probe) { return $probe.Trim() }
    }
    foreach ($cand in @('python3.12', 'python3', 'python')) {
        $cmd = Get-Command $cand -ErrorAction SilentlyContinue
        if ($cmd) {
            $ver = & $cmd.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ver) {
                $parts = $ver.Trim().Split('.')
                if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 11) {
                    return $cmd.Source
                }
            }
        }
    }
    return $null
}

function Find-CppCompiler {
    Refresh-SessionPath
    foreach ($name in @('clang++', 'g++')) {
        $c = Get-Command $name -ErrorAction SilentlyContinue
        if ($c) { return $c.Source }
    }
    $wingetPkgs = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages'
    if (Test-Path $wingetPkgs) {
        $found = Get-ChildItem -Path $wingetPkgs -Recurse -Filter 'clang++.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) {
            $env:Path = "$($found.DirectoryName);$env:Path"
            return $found.FullName
        }
    }
    return $null
}

$arch = if ($env:PROCESSOR_ARCHITECTURE -match 'ARM64') { 'arm64' } else { 'amd64' }
$rustTriple = if ($arch -eq 'arm64') { 'aarch64-pc-windows-gnullvm' } else { 'x86_64-pc-windows-gnullvm' }

Write-Host "==========================================================" -ForegroundColor Magenta
Write-Host "  PASADHI v1.1.0 Full-Stack Installer (Windows / $arch)" -ForegroundColor Magenta
Write-Host "  Install Dir : $InstallDir" -ForegroundColor Gray
Write-Host "  Git Ref     : $GitRef" -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Magenta

Write-Step "1/7 Checking & installing SDKs and compilers (Git, Python 3.12, Go >= 1.$GoMinMinor, Rust, C++20)"
Ensure-WingetPackage 'git' 'Git.Git' 'Git'

$pyExe = Find-Python312
if (-not $pyExe) {
    Ensure-WingetPackage '' 'Python.Python.3.12' 'Python 3.12'
    $pyExe = Find-Python312
    if (-not $pyExe) { throw 'Python 3.12 was installed but could not be located on PATH. Open a new terminal and re-run.' }
} else {
    Write-Host "  [ok] Python already installed ($pyExe)" -ForegroundColor Green
}

if (-not (Test-GoVersionOk)) {
    Ensure-WingetPackage '' 'GoLang.Go' 'Go SDK' -ForceInstall
    if (-not (Test-GoVersionOk)) {
        throw "Go >= 1.$GoMinMinor is required. Open a new terminal or install Go from https://go.dev/dl/ and re-run."
    }
}

Ensure-WingetPackage 'rustup' 'Rustlang.Rustup' 'Rustup Toolchain'

$cxx = Find-CppCompiler
if (-not $cxx) {
    Ensure-WingetPackage '' 'MartinStorsjo.LLVM-MinGW.UCRT' 'LLVM-MinGW UCRT (C++20 + lld linker)'
    $cxx = Find-CppCompiler
    if (-not $cxx) { throw 'LLVM-MinGW clang++ was installed but not found. Open a new terminal and re-run.' }
} else {
    Write-Host "  [ok] C++20 compiler already installed ($cxx)" -ForegroundColor Green
}

if ($WithDocker) {
    Ensure-WingetPackage 'docker' 'Docker.DockerDesktop' 'Docker Desktop (Offline AI VPS)'
}

Write-Step "2/7 Configuring Rust toolchain ($rustTriple — no 5 GB Visual Studio required)"
$rustupExe = (Get-Command rustup -ErrorAction Stop).Source
$installedToolchains = (& $rustupExe toolchain list 2>$null) -join "`n"
if ($installedToolchains -notmatch [regex]::Escape("stable-$rustTriple")) {
    & $rustupExe toolchain install "stable-$rustTriple" --profile minimal
    if ($LASTEXITCODE -ne 0) { throw "rustup toolchain install stable-$rustTriple failed" }
}
Write-Host "  [ok] Rust toolchain stable-$rustTriple ready" -ForegroundColor Green

Write-Step "3/7 Cloning PASADHI (sparse checkout — skips ~1.3 GB legacy archives)"
$repoUrl = 'https://github.com/camponggogo/pasadhi.git'
if (Test-Path (Join-Path $InstallDir '.git')) {
    Push-Location $InstallDir
    try {
        git fetch --depth 1 origin $GitRef
        if ($LASTEXITCODE -ne 0) { throw 'git fetch failed' }
        git checkout FETCH_HEAD
        if ($LASTEXITCODE -ne 0) { throw 'git checkout failed' }
    } finally {
        Pop-Location
    }
} else {
    if (Test-Path $InstallDir) {
        throw "Directory '$InstallDir' already exists and is not a git repo. Set `$env:PASADHI_DIR to a fresh folder."
    }
    git clone --depth 1 --filter=blob:none --sparse --branch $GitRef $repoUrl $InstallDir
    if ($LASTEXITCODE -ne 0) { throw 'git clone failed' }
    Push-Location $InstallDir
    try {
        git sparse-checkout set app core transport scripts docs brand paper
        if ($LASTEXITCODE -ne 0) { throw 'git sparse-checkout failed' }
    } finally {
        Pop-Location
    }
}

Write-Step "4/7 Creating Python virtual environment & installing dependencies"
$venvDir = Join-Path $InstallDir '.venv'
$venvPy  = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-Path $venvPy)) {
    & $pyExe -m venv $venvDir
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create Python venv' }
}
& $venvPy -m pip install --upgrade pip
& $venvPy -m pip install -r (Join-Path $InstallDir 'requirements.txt') pywebview==6.2.1 pystray==0.19.5
if ($LASTEXITCODE -ne 0) { throw 'pip install failed' }

Write-Step "5/7 Compiling native Polyglot Hybrid Number-System engines (Rust, C++20, Go PQC)"
$nativeBinDir = Join-Path $InstallDir 'app\native-bin'
$pqcBinDir    = Join-Path $InstallDir 'app\pqc-bin'
New-Item -ItemType Directory -Force -Path $nativeBinDir, $pqcBinDir | Out-Null

# 5a. Rust pasadhi-core (L3 Sexagesimal 60^4 + L4 512-trit POPCNT, std-only)
Push-Location (Join-Path $InstallDir 'core\rust')
try {
    & cargo "+stable-$rustTriple" test
    if ($LASTEXITCODE -ne 0) { throw 'Rust pasadhi-core tests failed' }
    & cargo "+stable-$rustTriple" build --release
    if ($LASTEXITCODE -ne 0) { throw 'Rust pasadhi-core release build failed' }
    Copy-Item -Force (Join-Path $InstallDir 'core\rust\target\release\pasadhi-core.exe') (Join-Path $nativeBinDir "pasadhi-core-windows-$arch.exe")
} finally {
    Pop-Location
}

# 5b. C++20 pasadhi-kernel (f32/int8 GEMM + Trit LUT-5 & POPCNT GEMV, stdlib-only)
Push-Location (Join-Path $InstallDir 'core\cpp')
try {
    $cppOut = Join-Path $InstallDir 'core\cpp\pasadhi-kernel.exe'
    & $cxx -O3 -std=c++20 -Wall -Wextra -o $cppOut pasadhi_kernel.cpp
    if ($LASTEXITCODE -ne 0) { throw 'C++20 pasadhi-kernel build failed' }
    Copy-Item -Force $cppOut (Join-Path $nativeBinDir "pasadhi-kernel-windows-$arch.exe")
} finally {
    Pop-Location
}

# 5c. Go pasadhi-pqc (TLS 1.3 X25519MLKEM768 + ML-KEM-768 envelopes + .psdi vaults, GOGC=50)
Push-Location (Join-Path $InstallDir 'transport\pqc')
try {
    $env:CGO_ENABLED = '0'
    & go test -count=1 ./...
    if ($LASTEXITCODE -ne 0) { throw 'Go pasadhi-pqc tests failed' }
    $pqcOut = Join-Path $pqcBinDir "pasadhi-pqc-windows-$arch.exe"
    & go build -trimpath -o $pqcOut .
    if ($LASTEXITCODE -ne 0) { throw 'Go pasadhi-pqc build failed' }
} finally {
    Pop-Location
}

Write-Step "6/7 Creating ready-to-run launchers & running verification checks"
$bootstrapPy = @'
"""Folder-name-independent launcher for PASADHI Work GUI and CLI."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    'pasadhi', ROOT / '__init__.py', submodule_search_locations=[str(ROOT)]
)
module = importlib.util.module_from_spec(spec)
sys.modules['pasadhi'] = module
spec.loader.exec_module(module)

mode = sys.argv.pop(1) if len(sys.argv) > 1 and sys.argv[1] in {'gui', 'cli'} else 'gui'
if mode == 'cli':
    from pasadhi.app.work_cli import main
    raise SystemExit(main())
from pasadhi.app.work_gui import main
main()
'@
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $InstallDir 'pasadhi_run.py'), $bootstrapPy, $utf8NoBom)

$startWork = "@echo off`r`ncd /d `"%~dp0`"`r`n`".venv\Scripts\python.exe`" pasadhi_run.py gui %*`r`n"
$startCli  = "@echo off`r`ncd /d `"%~dp0`"`r`n`".venv\Scripts\python.exe`" pasadhi_run.py cli %*`r`n"
[System.IO.File]::WriteAllText((Join-Path $InstallDir 'start-pasadhi.cmd'), $startWork, $utf8NoBom)
[System.IO.File]::WriteAllText((Join-Path $InstallDir 'start-pasadhi-cli.cmd'), $startCli, $utf8NoBom)

Write-Step "7/7 Running native engine self-tests & CLI smoke check"
& (Join-Path $nativeBinDir "pasadhi-core-windows-$arch.exe") version
& (Join-Path $nativeBinDir "pasadhi-core-windows-$arch.exe") sexa-split --workers 12
& (Join-Path $nativeBinDir "pasadhi-kernel-windows-$arch.exe") self-test
if ($LASTEXITCODE -ne 0) { throw 'C++20 self-test failed' }
& $venvPy (Join-Path $InstallDir 'pasadhi_run.py') cli --help | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'PASADHI CLI smoke check failed' }

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Green
Write-Host "  PASADHI v1.1.0 is installed and verified!" -ForegroundColor Green
Write-Host "  Location : $InstallDir" -ForegroundColor White
Write-Host "  Run GUI  : $InstallDir\start-pasadhi.cmd" -ForegroundColor White
Write-Host "  Run CLI  : $InstallDir\start-pasadhi-cli.cmd --help" -ForegroundColor White
Write-Host "==========================================================" -ForegroundColor Green

if ($Launch) {
    Start-Process -FilePath (Join-Path $InstallDir 'start-pasadhi.cmd') -WorkingDirectory $InstallDir
}
