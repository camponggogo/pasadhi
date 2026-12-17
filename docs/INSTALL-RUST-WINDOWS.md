# Repair Rust installation on Windows

Use the repository helper when the Rust step fails on Windows 10/11 or Windows
PowerShell 5.1:

```powershell
.\scripts\install-rust.ps1
```

The helper installs the minimal stable Rust toolchain for the current Windows
architecture. It does not require an administrator shell. It explicitly enables
TLS 1.2 for legacy Windows PowerShell, retries transient downloads, and checks
the installer against the SHA-256 sidecar from the official Rust distribution
server before running it. It does not disable certificate validation or use an
unverified mirror.

## If it still fails

- **Download/TLS/proxy error:** allow HTTPS access to `static.rust-lang.org` in
  the system proxy/firewall, confirm the system clock is correct, then rerun.
  Corporate TLS inspection can prevent the checksum or download from matching;
  do not bypass certificate validation.
- **`rustc` or Cargo is blocked after install:** check Windows Security's
  application-control and Code Integrity logs. Smart App Control on Windows 11
  can block unsigned Rust toolchain binaries; the installer cannot safely
  override that policy. This can look like an install failure even when
  rustup completed.
- **Native linking fails:** Rust's Windows MSVC target may need the Microsoft
  C++ Build Tools and Windows SDK. That is a separate build prerequisite from
  installing rustup itself.
- **Already-installed Rust:** the helper reuses the current user's rustup and
  installs/selects the requested toolchain instead of downloading another
  bootstrap executable.

Official references:

- [Install Rust](https://rust-lang.org/install/)
- [rustup manual installation and SHA-256 files](https://rust-lang.github.io/rustup/installation/other.html)
- [Microsoft Rust setup and Smart App Control notes](https://learn.microsoft.com/en-us/windows/dev-environment/rust/setup)
