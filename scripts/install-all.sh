#!/usr/bin/env bash
# PASADHI v1.1.0 Full-Stack One-Line Installer for Linux (Debian/Ubuntu/Fedora/Arch) & macOS.
# Installs Git, Python 3.12+, GTK/WebKit (Linux), C++20 compiler, Go >= 1.25, Rust (rustup),
# clones PASADHI via sparse checkout (skipping ~1.3 GB legacy archives), compiles
# Rust pasadhi-core + C++20 pasadhi-kernel + Go pasadhi-pqc, runs self-tests,
# and creates ready-to-run GUI & CLI launchers.
#
# One-liner (Linux / macOS):
#   curl -fsSL https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.sh | bash
#
# Optional environment variables:
#   PASADHI_DIR="$HOME/pasadhi" PASADHI_REF="main" PASADHI_WITH_DOCKER=1 PASADHI_LAUNCH=1

set -euo pipefail

INSTALL_DIR="${PASADHI_DIR:-$HOME/pasadhi}"
GIT_REF="${PASADHI_REF:-main}"
WITH_DOCKER="${PASADHI_WITH_DOCKER:-0}"
LAUNCH="${PASADHI_LAUNCH:-0}"
REPO_URL="https://github.com/camponggogo/pasadhi.git"
GO_MIN_MINOR=25
GO_FALLBACK_VER="1.27.4"
TMP_GO=""

cleanup() {
    if [[ -n "$TMP_GO" && -f "$TMP_GO" ]]; then
        rm -f "$TMP_GO"
    fi
}
trap cleanup EXIT

if [[ ! "$GIT_REF" =~ ^[A-Za-z0-9._/-]{1,80}$ ]]; then
    echo "Error: invalid PASADHI_REF: $GIT_REF" >&2
    exit 1
fi

step() {
    printf '\n==> %s\n' "$1"
}

OS_RAW="$(uname -s)"
ARCH_RAW="$(uname -m)"
case "$OS_RAW" in
    Linux)  OS="linux" ;;
    Darwin) OS="darwin" ;;
    *)      echo "Unsupported OS: $OS_RAW" >&2; exit 1 ;;
esac
case "$ARCH_RAW" in
    x86_64|amd64)  ARCH="amd64" ;;
    arm64|aarch64) ARCH="arm64" ;;
    *)             echo "Unsupported architecture: $ARCH_RAW" >&2; exit 1 ;;
esac

echo "=========================================================="
echo "  PASADHI v1.1.1 Full-Stack Installer ($OS / $ARCH)"
echo "  Install Dir : $INSTALL_DIR"
echo "  Git Ref     : $GIT_REF"
echo "=========================================================="

SUDO=""
if [[ "${EUID:-$(id -u)}" -ne 0 ]] && command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
fi

step "1/7 Installing system libraries, Python 3, Git, and C++20 compiler"
if [[ "$OS" == "linux" ]]; then
    if command -v apt-get >/dev/null 2>&1; then
        export DEBIAN_FRONTEND=noninteractive
        $SUDO apt-get update
        $SUDO apt-get install -y --no-install-recommends \
            git curl ca-certificates build-essential g++ pkg-config \
            python3 python3-venv python3-pip python3-dev
        $SUDO apt-get install -y --no-install-recommends \
            gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-ayatanaappindicator3-0.1 \
            libgirepository-2.0-dev libcairo2-dev || \
            echo "  [warn] Optional GTK/WebKit desktop packages skipped; PASADHI Work will open cleanly in your browser."
        if [[ "$WITH_DOCKER" == "1" ]] && ! command -v docker >/dev/null 2>&1; then
            $SUDO apt-get install -y docker.io || echo "  [warn] Docker install skipped."
        fi
    elif command -v dnf >/dev/null 2>&1; then
        dnf_pkgs=(git ca-certificates gcc-c++ make pkgconfig python3 python3-pip python3-devel tar gzip)
        command -v curl >/dev/null 2>&1 || dnf_pkgs+=(curl)
        $SUDO dnf install -y "${dnf_pkgs[@]}"
        $SUDO dnf install -y \
            gtk3 webkit2gtk4.1 gobject-introspection-devel cairo-devel || \
            echo "  [warn] Optional GTK/WebKit desktop packages skipped; PASADHI Work will open cleanly in your browser."
        if [[ "$WITH_DOCKER" == "1" ]] && ! command -v docker >/dev/null 2>&1; then
            $SUDO dnf install -y docker || echo "  [warn] Docker install skipped."
        fi
    elif command -v pacman >/dev/null 2>&1; then
        # Never run full-OS 'pacman -Syu' inside an app installer (can pull 800+ packages / 2.5 GiB
        # and fail with mirror 404s on Arch/CachyOS Live ISOs). Install only missing core tools.
        arch_missing=()
        command -v git >/dev/null 2>&1 || arch_missing+=(git)
        command -v curl >/dev/null 2>&1 || arch_missing+=(curl)
        command -v python3 >/dev/null 2>&1 || arch_missing+=(python)
        command -v tar >/dev/null 2>&1 || arch_missing+=(tar)
        if ! command -v c++ >/dev/null 2>&1 && ! command -v g++ >/dev/null 2>&1 && ! command -v clang++ >/dev/null 2>&1; then
            arch_missing+=(gcc)
        fi
        if [[ ${#arch_missing[@]} -gt 0 ]]; then
            echo "  [pacman] Installing missing core packages: ${arch_missing[*]}"
            $SUDO pacman -S --noconfirm --needed "${arch_missing[@]}" || \
                $SUDO pacman -Sy --noconfirm --needed "${arch_missing[@]}"
        else
            echo "  [ok] Core tools (git, curl, python3, C++20 compiler) already installed"
        fi
        # Optional GTK/WebKit for native window (browser fallback works if skipped)
        $SUDO pacman -S --noconfirm --needed gtk3 webkit2gtk-4.1 gobject-introspection cairo 2>/dev/null || \
            echo "  [warn] Optional GTK/WebKit packages skipped (mirror/DB); PASADHI Work will open cleanly in your browser."
        if [[ "$WITH_DOCKER" == "1" ]] && ! command -v docker >/dev/null 2>&1; then
            $SUDO pacman -S --noconfirm --needed docker || echo "  [warn] Docker install skipped."
        fi
    elif command -v zypper >/dev/null 2>&1; then
        $SUDO zypper --non-interactive install -y \
            git curl ca-certificates gcc gcc13-c++ make tar gzip \
            python311 python311-pip python311-devel || \
        $SUDO zypper --non-interactive install -y \
            git curl ca-certificates gcc-c++ make python3 python3-pip python3-devel tar gzip
        if [[ "$WITH_DOCKER" == "1" ]] && ! command -v docker >/dev/null 2>&1; then
            $SUDO zypper --non-interactive install -y docker || echo "  [warn] Docker install skipped."
        fi
    elif command -v apk >/dev/null 2>&1; then
        # Alpine Linux (musl libc): install native musl-linked rust/cargo & go via apk
        $SUDO apk add --no-cache \
            bash git curl ca-certificates g++ make pkgconf \
            python3 py3-pip python3-dev musl-dev linux-headers tar gzip \
            rust cargo go
        if [[ "$WITH_DOCKER" == "1" ]] && ! command -v docker >/dev/null 2>&1; then
            $SUDO apk add --no-cache docker || echo "  [warn] Docker install skipped."
        fi
    else
        echo "Warning: unknown Linux package manager. Ensure git, curl, g++/clang++, and python3 are installed." >&2
    fi
elif [[ "$OS" == "darwin" ]]; then
    if ! xcode-select -p >/dev/null 2>&1; then
        echo "Installing Apple Command Line Tools (C++20 clang++ & git)..."
        xcode-select --install || true
    fi
    if command -v brew >/dev/null 2>&1; then
        brew install git python@3.12 go || true
        if [[ "$WITH_DOCKER" == "1" ]] && ! command -v docker >/dev/null 2>&1; then
            brew install --cask docker || true
        fi
    else
        echo "Note: Homebrew not found. Continuing with system tools and direct Go/Rust installers."
    fi
fi

step "2/7 Checking & installing Rust (rustup stable) and Go (>= 1.${GO_MIN_MINOR})"
if [[ -f "$HOME/.cargo/env" ]]; then
    # shellcheck disable=SC1091
    source "$HOME/.cargo/env"
fi
if ! command -v cargo >/dev/null 2>&1; then
    curl -fsSL --proto '=https' --tlsv1.2 https://sh.rustup.rs | sh -s -- -y --profile minimal
    # shellcheck disable=SC1091
    source "$HOME/.cargo/env"
fi
echo "  [ok] Rust: $(rustc --version)"

need_go=1
if command -v go >/dev/null 2>&1; then
    go_ver="$(go version | awk '{print $3}' | sed 's/^go//')"
    go_major="$(printf '%s' "$go_ver" | cut -d. -f1 | sed 's/[^0-9].*//')"
    go_minor="$(printf '%s' "$go_ver" | cut -d. -f2 | sed 's/[^0-9].*//')"
    if [[ -n "$go_major" && -n "$go_minor" ]] && { [[ "$go_major" -gt 1 ]] || { [[ "$go_major" -eq 1 ]] && [[ "$go_minor" -ge "$GO_MIN_MINOR" ]]; }; }; then
        need_go=0
        echo "  [ok] Go: go$go_ver"
    fi
fi
if [[ "$need_go" == "1" ]]; then
    GO_LOCAL_DIR="$HOME/.local/pasadhi-go"
    mkdir -p "$GO_LOCAL_DIR"
    GO_TARBALL="go${GO_FALLBACK_VER}.${OS}-${ARCH}.tar.gz"
    TMP_GO="$(mktemp)"
    echo "  [install] Downloading Go $GO_FALLBACK_VER ($OS-$ARCH) into $GO_LOCAL_DIR..."
    curl -fsSL --proto '=https' --tlsv1.2 "https://go.dev/dl/${GO_TARBALL}" -o "$TMP_GO"
    rm -rf "$GO_LOCAL_DIR/go"
    tar -C "$GO_LOCAL_DIR" -xzf "$TMP_GO"
    rm -f "$TMP_GO"
    TMP_GO=""
    export PATH="$GO_LOCAL_DIR/go/bin:$PATH"
    echo "  [ok] Go: $(go version)"
fi

step "3/7 Cloning PASADHI (sparse checkout — skips ~1.3 GB legacy archives)"
if [[ -d "$INSTALL_DIR/.git" ]]; then
    git -C "$INSTALL_DIR" fetch --depth 1 origin "$GIT_REF"
    git -C "$INSTALL_DIR" checkout FETCH_HEAD
else
    if [[ -e "$INSTALL_DIR" ]]; then
        echo "Error: '$INSTALL_DIR' exists and is not a git repo. Set PASADHI_DIR to a fresh folder." >&2
        exit 1
    fi
    git clone --depth 1 --filter=blob:none --sparse --branch "$GIT_REF" "$REPO_URL" "$INSTALL_DIR"
    git -C "$INSTALL_DIR" sparse-checkout set --cone app core transport scripts docs brand paper
fi

step "4/7 Creating Python virtual environment & installing dependencies"
PYTHON_BIN="$(command -v python3.12 || command -v python3.13 || command -v python3.11 || command -v python3)"
if [[ "$OS" == "linux" ]]; then
    # Share OS site-packages on Linux so distro-provided GTK (gi/WebKit2) or Qt (PyQt/PySide) works without compiling C bindings.
    "$PYTHON_BIN" -m venv --system-site-packages "$INSTALL_DIR/.venv"
else
    "$PYTHON_BIN" -m venv "$INSTALL_DIR/.venv"
fi
"$INSTALL_DIR/.venv/bin/python" -m pip install --upgrade pip || true
"$INSTALL_DIR/.venv/bin/python" -m pip install -r "$INSTALL_DIR/requirements.txt" || \
    "$INSTALL_DIR/.venv/bin/python" -m pip install psutil zeroconf
"$INSTALL_DIR/.venv/bin/python" -m pip install pywebview==6.2.1 pystray==0.19.5 || \
    "$INSTALL_DIR/.venv/bin/python" -m pip install pywebview pystray || \
    echo "  [warn] pywebview/pystray skipped; PASADHI Work will open cleanly in your browser."
if [[ "$OS" == "linux" ]]; then
    if ! "$INSTALL_DIR/.venv/bin/python" -c "import gi; gi.require_version('Gtk','3.0')" >/dev/null 2>&1; then
        "$INSTALL_DIR/.venv/bin/python" -m pip install PyGObject pycairo || \
            echo "  [warn] PyGObject/pycairo skipped (PASADHI Work will auto-use Qt or your system browser)."
    fi
fi

step "5/7 Compiling native Polyglot Hybrid Number-System engines (Rust, C++20, Go PQC)"
NATIVE_BIN_DIR="$INSTALL_DIR/app/native-bin"
PQC_BIN_DIR="$INSTALL_DIR/app/pqc-bin"
mkdir -p "$NATIVE_BIN_DIR" "$PQC_BIN_DIR"

# 5a. Rust pasadhi-core (std-only)
(
    cd "$INSTALL_DIR/core/rust"
    cargo test
    cargo build --release
    cp -f "target/release/pasadhi-core" "$NATIVE_BIN_DIR/pasadhi-core-${OS}-${ARCH}"
    chmod 755 "$NATIVE_BIN_DIR/pasadhi-core-${OS}-${ARCH}"
)

# 5b. C++20 pasadhi-kernel (stdlib-only)
CXX_BIN="$(command -v g++-14 || command -v g++-13 || command -v g++-12 || command -v clang++ || command -v g++ || command -v c++)"
(
    cd "$INSTALL_DIR/core/cpp"
    "$CXX_BIN" -O3 -std=c++20 -Wall -Wextra -o pasadhi-kernel pasadhi_kernel.cpp
    cp -f pasadhi-kernel "$NATIVE_BIN_DIR/pasadhi-kernel-${OS}-${ARCH}"
    chmod 755 "$NATIVE_BIN_DIR/pasadhi-kernel-${OS}-${ARCH}"
)

# 5c. Go pasadhi-pqc (stdlib-only, GOGC=50)
(
    cd "$INSTALL_DIR/transport/pqc"
    CGO_ENABLED=0 go test -count=1 ./...
    CGO_ENABLED=0 go build -buildvcs=false -trimpath -o "$PQC_BIN_DIR/pasadhi-pqc-${OS}-${ARCH}" .
    chmod 755 "$PQC_BIN_DIR/pasadhi-pqc-${OS}-${ARCH}"
)

step "6/7 Creating ready-to-run launchers"
cat > "$INSTALL_DIR/pasadhi_run.py" <<'EOF'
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
EOF

cat > "$INSTALL_DIR/start-pasadhi.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$DIR/.venv/bin/python" "$DIR/pasadhi_run.py" gui "$@"
EOF

cat > "$INSTALL_DIR/start-pasadhi-cli.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$DIR/.venv/bin/python" "$DIR/pasadhi_run.py" cli "$@"
EOF
chmod 755 "$INSTALL_DIR/start-pasadhi.sh" "$INSTALL_DIR/start-pasadhi-cli.sh"

step "7/7 Running native engine self-tests & CLI smoke check"
"$NATIVE_BIN_DIR/pasadhi-core-${OS}-${ARCH}" version
"$NATIVE_BIN_DIR/pasadhi-core-${OS}-${ARCH}" sexa-split --workers 12
"$NATIVE_BIN_DIR/pasadhi-kernel-${OS}-${ARCH}" self-test
"$INSTALL_DIR/.venv/bin/python" "$INSTALL_DIR/pasadhi_run.py" cli --help >/dev/null

echo ""
echo "=========================================================="
echo "  PASADHI v1.1.1 is installed and verified!"
echo "  Location : $INSTALL_DIR"
echo "  Run GUI  : $INSTALL_DIR/start-pasadhi.sh"
echo "  Browser  : $INSTALL_DIR/start-pasadhi.sh --browser"
echo "  Run CLI  : $INSTALL_DIR/start-pasadhi-cli.sh --help"
echo "=========================================================="

if [[ "$LAUNCH" == "1" ]]; then
    exec "$INSTALL_DIR/start-pasadhi.sh"
fi
