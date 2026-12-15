# PASADHI v1.1.4 Full-Stack One-Line Installer for Windows (x64 / ARM64)
# Bare-PC & Zero-Admin Resilient:
# - Works on Windows PowerShell 5.1 & PowerShell 7+ with Python 3.11 - 3.14+.
# - Works on a fresh Windows 10/11 PC even WITHOUT winget, WITHOUT Visual Studio,
#   and WITHOUT Administrator privileges (falls back to official HTTPS user-space
#   downloads in %LOCALAPPDATA%\pasadhi-toolchains\).
# - Launches with the officially signed Python Software Foundation python.exe and
#   locally compiled Rust/C++20/Go engines (no unsigned internet PyInstaller .exe
#   SmartScreen block).
#
# One-liner (Windows PowerShell 5.1 / 7+):
#   irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex
#
# Optional environment variables before running:
#   $env:PASADHI_DIR         = "$HOME\pasadhi"
#   $env:PASADHI_REF         = "main"
#   $env:PASADHI_WITH_DOCKER      = "1"   # also install Docker Desktop for Offline AI VPS
#   $env:PASADHI_LAUNCH           = "1"   # auto-launch PASADHI Work after install
#   $env:PASADHI_DESKTOP_SHORTCUT = "1"   # "1"=yes, "0"=no, "ask"=prompt (default)
#   $env:PASADHI_STARTUP          = "1"   # "1"=yes, "0"=no, "ask"=prompt (default)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$InstallDir         = if ($env:PASADHI_DIR) { $env:PASADHI_DIR } else { Join-Path $HOME 'pasadhi' }
$GitRef             = if ($env:PASADHI_REF) { $env:PASADHI_REF } else { 'main' }
$WithDocker         = ($env:PASADHI_WITH_DOCKER -eq '1')
$Launch             = ($env:PASADHI_LAUNCH -eq '1')
$DesktopShortcutOpt = if ($env:PASADHI_DESKTOP_SHORTCUT) { $env:PASADHI_DESKTOP_SHORTCUT } else { 'ask' }
$StartupOpt         = if ($env:PASADHI_STARTUP) { $env:PASADHI_STARTUP } else { 'ask' }
$ToolchainRoot      = Join-Path $env:LOCALAPPDATA 'pasadhi-toolchains'
$GoMinMinor    = 25
$GoDirectVer   = '1.27.4'
$PyDirectVer   = '3.12.10'

if ($GitRef -notmatch '^[A-Za-z0-9._/-]{1,80}$') {
    throw "Invalid PASADHI_REF: $GitRef"
}

New-Item -ItemType Directory -Force -Path $ToolchainRoot | Out-Null

function Write-Step([string]$Msg) {
    Write-Host ""
    Write-Host "==> $Msg" -ForegroundColor Cyan
}

function Confirm-YesNo([string]$Question, [string]$Override) {
    $norm = if ($Override) { $Override.Trim().ToLowerInvariant() } else { 'ask' }
    if ($norm -in @('1', 'y', 'yes', 'true'))  { return $true }
    if ($norm -in @('0', 'n', 'no', 'false'))  { return $false }
    $isCi = ($env:CI -or $env:GITHUB_ACTIONS -or $env:NONINTERACTIVE)
    $isRedirected = $false
    try { $isRedirected = [Console]::IsInputRedirected } catch { $isRedirected = $true }
    if ($isCi -or -not [Environment]::UserInteractive -or $isRedirected) {
        Write-Host "  [info] Non-interactive session detected; skipping prompt: $Question (set env override to enable)" -ForegroundColor DarkGray
        return $false
    }
    try {
        $ans = Read-Host "$Question [Y/n]"
        if ([string]::IsNullOrWhiteSpace($ans)) { return $true }
        return ($ans.Trim().ToLowerInvariant() -in @('y', 'yes', '1'))
    } catch {
        return $false
    }
}

function New-PasadhiShortcut([string]$ShortcutPath, [string]$TargetPath, [string]$WorkDir, [string]$Description, [int]$WindowStyle = 1, [string]$IconPath = '') {
    $parent = Split-Path -Parent $ShortcutPath
    if ($parent -and -not (Test-Path $parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $wsh = New-Object -ComObject WScript.Shell
    $lnk = $wsh.CreateShortcut($ShortcutPath)
    $lnk.TargetPath = $TargetPath
    $lnk.WorkingDirectory = $WorkDir
    $lnk.Description = $Description
    $lnk.WindowStyle = $WindowStyle
    if ($IconPath -and (Test-Path $IconPath)) {
        $lnk.IconLocation = "$IconPath,0"
    }
    $lnk.Save()
}

# Safe native wrappers: in Windows PowerShell 5.1, $ErrorActionPreference='Stop'
# turns ANY stderr output from native executables (py, git, rustup, cargo, pip)
# into a terminating NativeCommandError even with 2>$null.
function Invoke-NativeQuiet([string]$Exe, [string[]]$ArgList) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $global:LASTEXITCODE = 0
        $out = & $Exe @ArgList 2>$null
        return [PSCustomObject]@{ ExitCode = $LASTEXITCODE; Output = ($out -join "`n").Trim() }
    } catch {
        return [PSCustomObject]@{ ExitCode = 1; Output = '' }
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Invoke-Native([string]$Exe, [string[]]$ArgList) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $global:LASTEXITCODE = 0
        & $Exe @ArgList | Out-Host
        return [int]$LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Add-ToSessionPath([string]$Dir) {
    if ($Dir -and (Test-Path $Dir)) {
        $parts = ($env:Path -split ';') | ForEach-Object { $_.Trim() } | Where-Object { $_ }
        if ($parts -notcontains $Dir) {
            $env:Path = "$Dir;$env:Path"
        }
    }
}

function Refresh-SessionPath {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user    = [Environment]::GetEnvironmentVariable('Path', 'User')
    $extra   = @(
        (Join-Path $HOME '.cargo\bin'),
        (Join-Path $ToolchainRoot 'go\bin'),
        (Join-Path $ToolchainRoot 'mingit\cmd'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\Scripts'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\Scripts'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\Scripts'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Git\cmd'),
        'C:\Program Files\Python312',
        'C:\Program Files\Python312\Scripts',
        'C:\Program Files\Python313',
        'C:\Program Files\Python314',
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

    foreach ($scanRoot in @((Join-Path $ToolchainRoot 'llvm-mingw'), (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages'))) {
        if (Test-Path $scanRoot) {
            $clang = Get-ChildItem -Path $scanRoot -Recurse -Filter 'clang++.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($clang) { Add-ToSessionPath $clang.DirectoryName }
        }
    }
}

function Download-File([string]$Url, [string]$Dest) {
    if (-not $Url.StartsWith('https://')) { throw "Refusing non-HTTPS URL: $Url" }
    Write-Host "  [download] $Url" -ForegroundColor Gray
    $prev = $ProgressPreference
    $ProgressPreference = 'SilentlyContinue'
    try {
        Invoke-WebRequest -Uri $Url -OutFile $Dest -UseBasicParsing
    } finally {
        $ProgressPreference = $prev
    }
}

function Try-WingetInstall([string]$WingetId, [string]$Label, [switch]$UserScope) {
    $wg = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $wg) { return $false }
    Write-Host "  [winget] Installing $Label ($WingetId)..." -ForegroundColor Yellow
    $argList = @('install', '--id', $WingetId, '--exact', '--silent', '--accept-package-agreements', '--accept-source-agreements')
    if ($UserScope) { $argList += @('--scope', 'user') }
    $res = Invoke-NativeQuiet $wg.Source $argList
    $ok = ($res.ExitCode -eq 0 -or $res.ExitCode -eq -1978335189)
    Refresh-SessionPath
    return $ok
}

function Ensure-Git([string]$Arch) {
    Refresh-SessionPath
    if (Get-Command git -ErrorAction SilentlyContinue) {
        Write-Host "  [ok] Git ready ($((Get-Command git).Source))" -ForegroundColor Green
        return
    }
    if (Try-WingetInstall 'Git.Git' 'Git' -UserScope) {
        if (Get-Command git -ErrorAction SilentlyContinue) {
            Write-Host "  [ok] Git ready ($((Get-Command git).Source))" -ForegroundColor Green
            return
        }
    }
    Write-Host "  [fallback] Downloading portable MinGit (zero-admin)..." -ForegroundColor Yellow
    $rel = Invoke-RestMethod -Uri 'https://api.github.com/repos/git-for-windows/git/releases/latest' -Headers @{'User-Agent'='PASADHI-Installer'}
    $pattern = if ($Arch -eq 'arm64') { 'MinGit-.*-arm64\.zip$' } else { 'MinGit-.*-64-bit\.zip$' }
    $asset = $rel.assets | Where-Object { $_.name -match $pattern -and $_.name -notmatch 'busybox' } | Select-Object -First 1
    if (-not $asset) { throw 'Could not locate official MinGit release asset.' }
    $zip = Join-Path $env:TEMP $asset.name
    Download-File $asset.browser_download_url $zip
    $dest = Join-Path $ToolchainRoot 'mingit'
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Expand-Archive -Path $zip -DestinationPath $dest -Force
    Remove-Item -Force $zip -ErrorAction SilentlyContinue
    Add-ToSessionPath (Join-Path $dest 'cmd')
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'MinGit extracted but git.exe was not found.' }
    Write-Host "  [ok] Portable MinGit ready ($((Get-Command git).Source))" -ForegroundColor Green
}

function Test-PythonCandidate([string]$ExePath) {
    if (-not $ExePath -or -not (Test-Path $ExePath)) { return $false }
    if ($ExePath -match 'WindowsApps\\python') { return $false }
    $r = Invoke-NativeQuiet $ExePath @('-c', "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if ($r.ExitCode -eq 0 -and $r.Output -match '^(\d+)\.(\d+)$') {
        $maj = [int]$Matches[1]; $min = [int]$Matches[2]
        if ($maj -eq 3 -and $min -ge 11) { return $true }
    }
    return $false
}

function Find-Python {
    Refresh-SessionPath
    # 1. Prefer Python 3.12 / 3.13 / 3.11 via py launcher, then any Python 3.11+ (e.g. 3.14)
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        foreach ($tag in @('-3.12', '-3.13', '-3.11', '-3')) {
            $r = Invoke-NativeQuiet $pyLauncher.Source @($tag, '-c', 'import sys; print(sys.executable)')
            if ($r.ExitCode -eq 0 -and (Test-PythonCandidate $r.Output)) {
                return $r.Output
            }
        }
    }
    # 2. Check standard user & machine install directories
    $explicit = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        'C:\Program Files\Python312\python.exe',
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'),
        'C:\Program Files\Python313\python.exe',
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'),
        'C:\Program Files\Python311\python.exe',
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe'),
        'C:\Program Files\Python314\python.exe'
    )
    foreach ($p in $explicit) {
        if (Test-PythonCandidate $p) { return $p }
    }
    # 3. Check PATH commands
    foreach ($cand in @('python3.12', 'python3.13', 'python3', 'python')) {
        $cmd = Get-Command $cand -ErrorAction SilentlyContinue
        if ($cmd -and (Test-PythonCandidate $cmd.Source)) { return $cmd.Source }
    }
    return $null
}

function Ensure-Python([string]$Arch) {
    $py = Find-Python
    if ($py) {
        $v = (Invoke-NativeQuiet $py @('--version')).Output
        Write-Host "  [ok] Python ready ($v at $py)" -ForegroundColor Green
        return $py
    }
    if (Try-WingetInstall 'Python.Python.3.12' 'Python 3.12' -UserScope) {
        $py = Find-Python
        if ($py) {
            Write-Host "  [ok] Python ready ($py)" -ForegroundColor Green
            return $py
        }
    }
    Write-Host "  [fallback] Installing official Python $PyDirectVer (user-scope, PSF-signed)..." -ForegroundColor Yellow
    $suffix = if ($Arch -eq 'arm64') { 'arm64' } else { 'amd64' }
    $exe = Join-Path $env:TEMP "python-$PyDirectVer-$suffix.exe"
    Download-File "https://www.python.org/ftp/python/$PyDirectVer/python-$PyDirectVer-$suffix.exe" $exe
    $proc = Start-Process -FilePath $exe -ArgumentList '/quiet','InstallAllUsers=0','PrependPath=1','Include_test=0','Include_doc=0','Include_pip=1' -Wait -PassThru
    Remove-Item -Force $exe -ErrorAction SilentlyContinue
    if ($proc.ExitCode -ne 0) { throw "Official Python installer exited with code $($proc.ExitCode)" }
    $py = Find-Python
    if (-not $py) { throw 'Python 3.12 was installed but could not be located. Open a new PowerShell window and re-run.' }
    Write-Host "  [ok] Python ready ($py)" -ForegroundColor Green
    return $py
}

function Test-GoVersionOk {
    Refresh-SessionPath
    $goCmd = Get-Command go -ErrorAction SilentlyContinue
    if (-not $goCmd) { return $false }
    $r = Invoke-NativeQuiet $goCmd.Source @('version')
    if ($r.ExitCode -eq 0 -and $r.Output -match 'go(\d+)\.(\d+)') {
        $maj = [int]$Matches[1]; $min = [int]$Matches[2]
        if ($maj -gt 1 -or ($maj -eq 1 -and $min -ge $GoMinMinor)) {
            Write-Host "  [ok] Go ready ($($r.Output))" -ForegroundColor Green
            return $true
        }
        Write-Host "  [upgrade] Found $($r.Output), but PASADHI PQC requires Go >= 1.$GoMinMinor" -ForegroundColor Yellow
    }
    return $false
}

function Ensure-Go([string]$Arch) {
    if (Test-GoVersionOk) { return }
    Write-Host "  [install] Downloading official Go $GoDirectVer portable zip (zero-admin)..." -ForegroundColor Yellow
    $zipName = "go$GoDirectVer.windows-$Arch.zip"
    $zip = Join-Path $env:TEMP $zipName
    Download-File "https://go.dev/dl/$zipName" $zip
    $goDest = Join-Path $ToolchainRoot 'go'
    if (Test-Path $goDest) { Remove-Item -Recurse -Force $goDest }
    Expand-Archive -Path $zip -DestinationPath $ToolchainRoot -Force
    Remove-Item -Force $zip -ErrorAction SilentlyContinue
    Add-ToSessionPath (Join-Path $goDest 'bin')
    if (-not (Test-GoVersionOk)) { throw "Go $GoDirectVer failed to activate." }
}

function Find-CppCompiler {
    Refresh-SessionPath
    # Prefer llvm-mingw / g++ first to avoid MSVC STL version mismatch with standalone LLVM Clang
    foreach ($name in @('g++', 'clang++')) {
        $c = Get-Command $name -ErrorAction SilentlyContinue
        if ($c) { return $c.Source }
    }
    return $null
}

function Find-MsvcLinker {
    if (Get-Command link.exe -ErrorAction SilentlyContinue) { return $true }
    $vswhere = 'C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe'
    if (Test-Path $vswhere) {
        $r = Invoke-NativeQuiet $vswhere @('-latest', '-products', '*', '-requires', 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '-property', 'installationPath')
        if ($r.ExitCode -eq 0 -and $r.Output) { return $true }
    }
    return $false
}

function Select-RustTriple([string]$Arch) {
    Refresh-SessionPath
    $cpu = if ($Arch -eq 'arm64') { 'aarch64' } else { 'x86_64' }
    if (Get-Command "$cpu-w64-mingw32-clang" -ErrorAction SilentlyContinue) {
        return "$cpu-pc-windows-gnullvm"
    }
    if (Find-MsvcLinker) {
        return "$cpu-pc-windows-msvc"
    }
    if (Get-Command 'gcc' -ErrorAction SilentlyContinue) {
        return "$cpu-pc-windows-gnu"
    }
    return "$cpu-pc-windows-gnullvm"
}

function Ensure-LlvmMinGW([string]$Arch) {
    $cpu = if ($Arch -eq 'arm64') { 'aarch64' } else { 'x86_64' }
    if (Get-Command "$cpu-w64-mingw32-clang" -ErrorAction SilentlyContinue) { return }
    if (Try-WingetInstall 'MartinStorsjo.LLVM-MinGW.UCRT' 'LLVM-MinGW UCRT (C++20 + lld)') {
        if (Get-Command "$cpu-w64-mingw32-clang" -ErrorAction SilentlyContinue) { return }
    }
    Write-Host "  [fallback] Downloading official LLVM-MinGW UCRT zip (zero-admin, no Visual Studio)..." -ForegroundColor Yellow
    $rel = Invoke-RestMethod -Uri 'https://api.github.com/repos/mstorsjo/llvm-mingw/releases/latest' -Headers @{'User-Agent'='PASADHI-Installer'}
    $pattern = if ($Arch -eq 'arm64') { 'llvm-mingw-.*-ucrt-aarch64\.zip$' } else { 'llvm-mingw-.*-ucrt-x86_64\.zip$' }
    $asset = $rel.assets | Where-Object { $_.name -match $pattern } | Select-Object -First 1
    if (-not $asset) { throw 'Could not locate official LLVM-MinGW UCRT release asset.' }
    $zip = Join-Path $env:TEMP $asset.name
    Download-File $asset.browser_download_url $zip
    $dest = Join-Path $ToolchainRoot 'llvm-mingw'
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Expand-Archive -Path $zip -DestinationPath $dest -Force
    Remove-Item -Force $zip -ErrorAction SilentlyContinue
    Refresh-SessionPath
}

function Ensure-CppCompiler([string]$Arch) {
    $cxx = Find-CppCompiler
    if ($cxx) {
        Write-Host "  [ok] C++20 compiler ready ($cxx)" -ForegroundColor Green
        return $cxx
    }
    Ensure-LlvmMinGW $Arch
    $cxx = Find-CppCompiler
    if (-not $cxx) { throw 'LLVM-MinGW extracted but clang++.exe was not found.' }
    Write-Host "  [ok] Portable LLVM-MinGW ready ($cxx)" -ForegroundColor Green
    return $cxx
}

function Ensure-Rust([string]$Arch, [string]$RustTriple) {
    Refresh-SessionPath
    $rustupCmd = Get-Command rustup -ErrorAction SilentlyContinue
    if (-not $rustupCmd) {
        Write-Host "  [install] Installing Rust via official rustup-init.exe (minimal profile, zero-admin)..." -ForegroundColor Yellow
        $urlArch = if ($Arch -eq 'arm64') { 'aarch64' } else { 'x86_64' }
        $initExe = Join-Path $env:TEMP 'pasadhi-rustup-init.exe'
        Download-File "https://win.rustup.rs/$urlArch" $initExe
        $proc = Start-Process -FilePath $initExe -ArgumentList '-y','--profile','minimal','--default-toolchain',"stable-$RustTriple" -Wait -PassThru
        Remove-Item -Force $initExe -ErrorAction SilentlyContinue
        if ($proc.ExitCode -ne 0) { throw "rustup-init failed (exit $($proc.ExitCode))" }
        Refresh-SessionPath
        $rustupCmd = Get-Command rustup -ErrorAction Stop
    }
    $installed = (Invoke-NativeQuiet $rustupCmd.Source @('toolchain', 'list')).Output
    if ($installed -notmatch [regex]::Escape("stable-$RustTriple")) {
        $rc = Invoke-Native $rustupCmd.Source @('toolchain', 'install', "stable-$RustTriple", '--profile', 'minimal')
        if ($rc -ne 0) { throw "rustup toolchain install stable-$RustTriple failed" }
    }
    Write-Host "  [ok] Rust toolchain stable-$RustTriple ready" -ForegroundColor Green
}

function Check-WebView2 {
    $keys = @(
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
        'HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
        'HKCU:\Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    )
    foreach ($k in $keys) {
        if (Test-Path $k) {
            $pv = (Get-ItemProperty -Path $k -ErrorAction SilentlyContinue).pv
            if ($pv -and $pv -ne '0.0.0.0') {
                Write-Host "  [ok] Microsoft Edge WebView2 Runtime detected ($pv)" -ForegroundColor Green
                return
            }
        }
    }
    Write-Host "  [info] WebView2 Runtime not found; trying silent install (will fall back to browser mode if unavailable)..." -ForegroundColor Yellow
    [void](Try-WingetInstall 'Microsoft.EdgeWebView2Runtime' 'Edge WebView2 Runtime')
}

$arch = if ($env:PROCESSOR_ARCHITECTURE -match 'ARM64') { 'arm64' } else { 'amd64' }

Write-Host "==================================================================" -ForegroundColor Magenta
Write-Host "  PASADHI v1.1.4 Full-Stack Installer (Windows / $arch)" -ForegroundColor Magenta
Write-Host "  Bare-PC & Zero-Admin Resilient (PSF-signed Python + local build)" -ForegroundColor Gray
Write-Host "  Install Dir : $InstallDir" -ForegroundColor Gray
Write-Host "  Toolchains  : $ToolchainRoot" -ForegroundColor Gray
Write-Host "==================================================================" -ForegroundColor Magenta

Write-Step "1/8 Ensuring Git, Python 3.11+, Go >= 1.$GoMinMinor, C++20, and WebView2"
Ensure-Git $arch
$pyExe = Ensure-Python $arch
Ensure-Go $arch
$cxx = Ensure-CppCompiler $arch
Check-WebView2

$rustTriple = Select-RustTriple $arch
if ($rustTriple -match 'gnullvm') { Ensure-LlvmMinGW $arch }

if ($WithDocker) {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        [void](Try-WingetInstall 'Docker.DockerDesktop' 'Docker Desktop (Offline AI VPS)')
    } else {
        Write-Host "  [ok] Docker already installed" -ForegroundColor Green
    }
}

Write-Step "2/8 Configuring Rust toolchain ($rustTriple - no Visual Studio required)"
Ensure-Rust $arch $rustTriple

Write-Step "3/8 Cloning PASADHI (sparse checkout - skips ~1.3 GB legacy archives)"
$repoUrl = 'https://github.com/camponggogo/pasadhi.git'
$gitExe  = (Get-Command git -ErrorAction Stop).Source
if (Test-Path (Join-Path $InstallDir '.git')) {
    Push-Location $InstallDir
    try {
        if ((Invoke-Native $gitExe @('fetch', '--depth', '1', 'origin', $GitRef)) -ne 0) { throw 'git fetch failed' }
        if ((Invoke-Native $gitExe @('checkout', 'FETCH_HEAD')) -ne 0) { throw 'git checkout failed' }
    } finally {
        Pop-Location
    }
} else {
    if (Test-Path $InstallDir) {
        throw "Directory '$InstallDir' already exists and is not a git repo. Set `$env:PASADHI_DIR to a fresh folder."
    }
    if ((Invoke-Native $gitExe @('clone', '--depth', '1', '--filter=blob:none', '--sparse', '--branch', $GitRef, $repoUrl, $InstallDir)) -ne 0) {
        throw 'git clone failed'
    }
    Push-Location $InstallDir
    try {
        if ((Invoke-Native $gitExe @('sparse-checkout', 'set', '--cone', 'app', 'core', 'transport', 'scripts', 'docs', 'brand', 'paper', 'pasadhi_model')) -ne 0) {
            throw 'git sparse-checkout failed'
        }
    } finally {
        Pop-Location
    }
}

Write-Step "4/8 Creating Python virtual environment & installing dependencies"
$venvDir = Join-Path $InstallDir '.venv'
$venvPy  = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-Path $venvPy)) {
    if ((Invoke-Native $pyExe @('-m', 'venv', $venvDir)) -ne 0) { throw 'Failed to create Python venv' }
}
[void](Invoke-Native $venvPy @('-m', 'pip', 'install', '--upgrade', 'pip'))
$reqFile = Join-Path $InstallDir 'requirements.txt'
if ((Invoke-Native $venvPy @('-m', 'pip', 'install', '-r', $reqFile)) -ne 0) {
    Write-Host "  [info] Retrying core Python dependencies with latest compatible wheels..." -ForegroundColor Yellow
    if ((Invoke-Native $venvPy @('-m', 'pip', 'install', 'psutil', 'zeroconf')) -ne 0) {
        throw 'Core Python dependency install (psutil, zeroconf) failed'
    }
}
if ((Invoke-Native $venvPy @('-m', 'pip', 'install', 'pywebview==6.2.1', 'pystray==0.19.5')) -ne 0) {
    Write-Host "  [info] Retrying desktop window packages (pywebview, pystray)..." -ForegroundColor Yellow
    if ((Invoke-Native $venvPy @('-m', 'pip', 'install', 'pywebview', 'pystray')) -ne 0) {
        Write-Host "  [warn] Native pywebview wheel unavailable for this Python version; PASADHI Work will open cleanly in your browser." -ForegroundColor Yellow
    }
}

Write-Step "5/8 Compiling native Polyglot Hybrid Number-System engines locally (Rust, C++20, Go PQC)"
$nativeBinDir = Join-Path $InstallDir 'app\native-bin'
$pqcBinDir    = Join-Path $InstallDir 'app\pqc-bin'
New-Item -ItemType Directory -Force -Path $nativeBinDir, $pqcBinDir | Out-Null

# 5a. Rust pasadhi-core (L3 Sexagesimal 60^4 + L4 512-trit POPCNT, std-only)
$cargoExe = (Get-Command cargo -ErrorAction Stop).Source
Push-Location (Join-Path $InstallDir 'core\rust')
try {
    if ((Invoke-Native $cargoExe @("+stable-$rustTriple", 'test')) -ne 0) { throw 'Rust pasadhi-core tests failed' }
    if ((Invoke-Native $cargoExe @("+stable-$rustTriple", 'build', '--release')) -ne 0) { throw 'Rust pasadhi-core release build failed' }
    Copy-Item -Force (Join-Path $InstallDir 'core\rust\target\release\pasadhi-core.exe') (Join-Path $nativeBinDir "pasadhi-core-windows-$arch.exe")
} finally {
    Pop-Location
}

# 5b. C++20 pasadhi-kernel (f32/int8 GEMM + Trit LUT-5 & POPCNT GEMV, stdlib-only)
Push-Location (Join-Path $InstallDir 'core\cpp')
try {
    $cppOut = Join-Path $InstallDir 'core\cpp\pasadhi-kernel.exe'
    $rc = Invoke-Native $cxx @('-O3', '-std=c++20', '-Wall', '-Wextra', '-o', $cppOut, 'pasadhi_kernel.cpp')
    if ($rc -ne 0) {
        $rc = Invoke-Native $cxx @('-O3', '-std=c++20', '-D_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH', '-Wall', '-Wextra', '-o', $cppOut, 'pasadhi_kernel.cpp')
    }
    if ($rc -ne 0) { throw 'C++20 pasadhi-kernel build failed' }
    Copy-Item -Force $cppOut (Join-Path $nativeBinDir "pasadhi-kernel-windows-$arch.exe")
} finally {
    Pop-Location
}

# 5c. Go pasadhi-pqc (TLS 1.3 X25519MLKEM768 + ML-KEM-768 envelopes + .psdi vaults, GOGC=50)
$goExe = (Get-Command go -ErrorAction Stop).Source
Push-Location (Join-Path $InstallDir 'transport\pqc')
try {
    $env:CGO_ENABLED = '0'
    if ((Invoke-Native $goExe @('test', '-count=1', './...')) -ne 0) { throw 'Go pasadhi-pqc tests failed' }
    $pqcOut = Join-Path $pqcBinDir "pasadhi-pqc-windows-$arch.exe"
    if ((Invoke-Native $goExe @('build', '-buildvcs=false', '-trimpath', '-o', $pqcOut, '.')) -ne 0) { throw 'Go pasadhi-pqc build failed' }
} finally {
    Pop-Location
}

Write-Step "6/8 Creating ready-to-run launchers (uses PSF-signed python.exe)"
$bootstrapPy = @'
"""Folder-name-independent launcher for PASADHI Work GUI and CLI."""
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parent
pkg = types.ModuleType('pasadhi')
pkg.__path__ = [str(ROOT)]
pkg.__file__ = str(ROOT / '__init__.py')
sys.modules['pasadhi'] = pkg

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

Write-Step "7/8 Running native engine self-tests & CLI smoke check"
if ((Invoke-Native (Join-Path $nativeBinDir "pasadhi-core-windows-$arch.exe") @('version')) -ne 0) { throw 'Rust core version check failed' }
if ((Invoke-Native (Join-Path $nativeBinDir "pasadhi-core-windows-$arch.exe") @('sexa-split', '--workers', '12')) -ne 0) { throw 'Rust sexa-split check failed' }
if ((Invoke-Native (Join-Path $nativeBinDir "pasadhi-kernel-windows-$arch.exe") @('self-test')) -ne 0) { throw 'C++20 self-test failed' }
$cliCheck = Invoke-NativeQuiet $venvPy @((Join-Path $InstallDir 'pasadhi_run.py'), 'cli', '--help')
if ($cliCheck.ExitCode -ne 0) { throw 'PASADHI CLI smoke check failed' }

Write-Step "8/8 Desktop shortcut & Windows Startup setup"
$createdDesktop = $false
$createdStartup = $false
$targetCmd = Join-Path $InstallDir 'start-pasadhi.cmd'
$iconIco = Join-Path $InstallDir 'brand\pasadhi.ico'
if (-not (Test-Path $iconIco)) {
    $iconPng = Join-Path $InstallDir 'brand\logo-light-transparent.png'
    if (Test-Path $iconPng) {
        Invoke-NativeQuiet $venvPy @('-c', "from PIL import Image; im=Image.open(r'$iconPng').convert('RGBA'); im.save(r'$iconIco', format='ICO', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])") | Out-Null
    }
}

if (Confirm-YesNo 'Create a Desktop shortcut for PASADHI Work?' $DesktopShortcutOpt) {
    try {
        $desktopDir = [Environment]::GetFolderPath('Desktop')
        if ($desktopDir -and (Test-Path $desktopDir)) {
            $desktopLnk = Join-Path $desktopDir 'PASADHI Work.lnk'
            New-PasadhiShortcut $desktopLnk $targetCmd $InstallDir 'PASADHI Work v1.1.4 - Sovereign Offline AI & Local Compute' 7 $iconIco
            $createdDesktop = $true
            Write-Host "  [ok] Desktop shortcut created: $desktopLnk" -ForegroundColor Green
        } else {
            Write-Host "  [warn] Desktop folder not found; skipped Desktop shortcut." -ForegroundColor Yellow
        }
        $startMenuDir = [Environment]::GetFolderPath('Programs')
        if ($startMenuDir -and (Test-Path $startMenuDir)) {
            $menuLnk = Join-Path $startMenuDir 'PASADHI Work.lnk'
            New-PasadhiShortcut $menuLnk $targetCmd $InstallDir 'PASADHI Work v1.1.4 - Sovereign Offline AI & Local Compute' 7 $iconIco
            Write-Host "  [ok] Start Menu shortcut created: $menuLnk" -ForegroundColor Green
        }
    } catch {
        Write-Host "  [warn] Could not create Desktop shortcut: $($_.Exception.Message)" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [skip] Desktop shortcut not created." -ForegroundColor DarkGray
}

if (Confirm-YesNo 'Add PASADHI Work to Windows Startup (auto-start on login)?' $StartupOpt) {
    try {
        $startupDir = [Environment]::GetFolderPath('Startup')
        if ($startupDir) {
            $startupLnk = Join-Path $startupDir 'PASADHI Work.lnk'
            New-PasadhiShortcut $startupLnk $targetCmd $InstallDir 'PASADHI Work v1.1.4 - Auto-start on login' 7 $iconIco
            $createdStartup = $true
            Write-Host "  [ok] Startup shortcut created: $startupLnk" -ForegroundColor Green
        } else {
            Write-Host "  [warn] Windows Startup folder unavailable; skipped." -ForegroundColor Yellow
        }
    } catch {
        Write-Host "  [warn] Could not create Windows Startup shortcut: $($_.Exception.Message)" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [skip] Windows Startup entry not created." -ForegroundColor DarkGray
}

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  PASADHI v1.1.4 is installed and verified!" -ForegroundColor Green
Write-Host "  Location : $InstallDir" -ForegroundColor White
Write-Host "  Run GUI  : $InstallDir\start-pasadhi.cmd" -ForegroundColor White
Write-Host "  Run CLI  : $InstallDir\start-pasadhi-cli.cmd --help" -ForegroundColor White
if ($createdDesktop) { Write-Host "  Desktop  : PASADHI Work.lnk (ready)" -ForegroundColor White }
if ($createdStartup) { Write-Host "  Startup  : Windows Startup enabled (zero-admin)" -ForegroundColor White }
Write-Host "==================================================================" -ForegroundColor Green

if ($Launch) {
    Start-Process -FilePath (Join-Path $InstallDir 'start-pasadhi.cmd') -WorkingDirectory $InstallDir
}
