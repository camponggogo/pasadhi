# Code Signing Policy — PASADHI

## Overview

This project publishes free, open-source software under the **MIT License** at https://github.com/camponggogo/pasadhi. Official Windows binaries (`pasadhi-work.exe`, `pasadhi-cli.exe`, `pasadhi-core-windows-amd64.exe`, `pasadhi-kernel-windows-amd64.exe`, and `pasadhi-pqc-windows-amd64.exe`) are built transparently from public source code on GitHub-hosted runners via `.github/workflows/release.yml`.

## Attribution

> Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/). *(Applies to official Windows release binaries signed through the SignPath Foundation Open Source program once enrollment is active.)*

## Team Roles & Governance

- **Committers and Reviewers:** Project maintainers with write access to `camponggogo/pasadhi` (`@camponggogo` / Supakrit Wapakpetch).
- **Approvers:** Designated release approvers (`@camponggogo`) who review the exact Git tag, GitHub Actions workflow run, and SHA-256 checksums before authorizing any release signing request.
- **Zero Unverified Local Binaries in CI Signing:** Production signing requests are submitted exclusively from unmodified GitHub-hosted workflow artifacts built directly from tagged commits on `main`.

## Privacy & Security Commitment

- PASADHI runs **offline by default** with zero telemetry, zero analytics, and zero advertisements.
- All three native engines (`core/rust`, `core/cpp`, `transport/pqc`) compile with **zero third-party native dependencies** and are audited against the CISA Known Exploited Vulnerabilities (KEV) catalog prior to release.
- See [PRIVACY.md](PRIVACY.md) for the complete Privacy Policy.

## Contact

- **Project Maintainer:** Supakrit Wapakpetch (`campong@gmail.com`)
- **Repository:** https://github.com/camponggogo/pasadhi
- **Website:** https://campong.co.th/projects/pasadhi/
