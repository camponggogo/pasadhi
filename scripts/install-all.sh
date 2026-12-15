#!/usr/bin/env bash
# PASADHI v1.1.4 Full-Stack One-Line Installer for Linux, macOS, and Android (Termux).
# Installs Git, Python 3.11+, GTK/Qt (Linux), C++20 compiler, Go >= 1.25, Rust (rustup),
# clones PASADHI via sparse checkout (skipping ~1.3 GB legacy archives), compiles
# Rust pasadhi-core + C++20 pasadhi-kernel + Go pasadhi-pqc, runs self-tests,
# creates ready-to-run GUI & CLI launchers, and optionally sets up Desktop shortcut + Startup.
#
# One-liner (Linux / macOS / Android Termux):
#   curl -fsSL https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.sh | bash
#
# Optional environment variables:
#   PASADHI_DIR="$HOME/pasadhi" PASADHI_REF="main" PASADHI_WITH_DOCKER=1 PASADHI_LAUNCH=1
#   PASADHI_DESKTOP_SHORTCUT="ask|1|0" PASADHI_STARTUP="ask|1|0"

set -euo pipefail

INSTALL_DIR="${PASADHI_DIR:-$HOME/pasadhi}"
GIT_REF="${PASADHI_REF:-main}"
WITH_DOCKER="${PASADHI_WITH_DOCKER:-0}"
LAUNCH="${PASADHI_LAUNCH:-0}"
DESKTOP_SHORTCUT_OPT="${PASADHI_DESKTOP_SHORTCUT:-ask}"
STARTUP_OPT="${PASADHI_STARTUP:-ask}"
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

ask_yes_no() {
    local prompt="$1"
    local override="${2:-ask}"
    local norm
    norm="$(printf '%s' "$override" | tr '[:upper:]' '[:lower:]')"
    case "$norm" in
        1|y|yes|true) return 0 ;;
        0|n|no|false) return 1 ;;
    esac
    if [[ -n "${CI:-}" || -n "${GITHUB_ACTIONS:-}" || -n "${NONINTERACTIVE:-}" || ! -t 1 || ! -r /dev/tty ]]; then
        echo "  [info] Non-interactive session detected; skipping prompt: $prompt (set env override to enable)"
        return 1
    fi
    local reply=""
    printf '%s [Y/n]: ' "$prompt" >/dev/tty
    if ! IFS= read -r reply </dev/tty; then
        return 1
    fi
    reply="$(printf '%s' "$reply" | tr '[:upper:]' '[:lower:]')"
    [[ -z "$reply" || "$reply" == "y" || "$reply" == "yes" || "$reply" == "1" ]]
}

OS_RAW="$(uname -s)"
ARCH_RAW="$(uname -m)"
IS_ANDROID=0
if [[ -n "${TERMUX_VERSION:-}" || -d "/data/data/com.termux/files/usr" || "$(uname -o 2>/dev/null || true)" == "Android" ]]; then
    IS_ANDROID=1
fi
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

PLATFORM_LABEL="$OS"
if [[ "$IS_ANDROID" == "1" ]]; then
    PLATFORM_LABEL="android-termux"
fi

echo "=========================================================="
echo "  PASADHI v1.1.4 Full-Stack Installer ($PLATFORM_LABEL / $ARCH)"
echo "  Install Dir : $INSTALL_DIR"
echo "  Git Ref     : $GIT_REF"
echo "=========================================================="

SUDO=""
if [[ "$IS_ANDROID" != "1" && "${EUID:-$(id -u)}" -ne 0 ]] && command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
fi

step "1/8 Installing system libraries, Python 3, Git, and C++20 compiler"
if [[ "$IS_ANDROID" == "1" ]]; then
    if command -v pkg >/dev/null 2>&1; then
        pkg update -y || true
        pkg install -y git curl clang python rust golang || \
            echo "  [warn] Some Termux packages could not be installed; continuing with available tools."
    else
        echo "Warning: Termux pkg not found. Ensure git, curl, clang, python, rust, and golang are installed." >&2
    fi
elif [[ "$OS" == "linux" ]]; then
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

step "2/8 Checking & installing Rust (rustup stable) and Go (>= 1.${GO_MIN_MINOR})"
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

step "3/8 Cloning PASADHI (sparse checkout — skips ~1.3 GB legacy archives)"
if [[ -d "$INSTALL_DIR/.git" ]]; then
    git -C "$INSTALL_DIR" fetch --depth 1 origin "$GIT_REF"
    git -C "$INSTALL_DIR" checkout FETCH_HEAD
else
    if [[ -e "$INSTALL_DIR" ]]; then
        echo "Error: '$INSTALL_DIR' exists and is not a git repo. Set PASADHI_DIR to a fresh folder." >&2
        exit 1
    fi
    git clone --depth 1 --filter=blob:none --sparse --branch "$GIT_REF" "$REPO_URL" "$INSTALL_DIR"
    git -C "$INSTALL_DIR" sparse-checkout set --cone app core transport scripts docs brand paper pasadhi_model
fi

step "4/8 Creating Python virtual environment & installing dependencies"
PYTHON_BIN="$(command -v python3.12 || command -v python3.13 || command -v python3.11 || command -v python3)"
if [[ "$OS" == "linux" ]]; then
    # Share OS site-packages on Linux/Termux so distro-provided GTK (gi/WebKit2) or Qt (PyQt/PySide) works without compiling C bindings.
    "$PYTHON_BIN" -m venv --system-site-packages "$INSTALL_DIR/.venv"
else
    "$PYTHON_BIN" -m venv "$INSTALL_DIR/.venv"
fi
"$INSTALL_DIR/.venv/bin/python" -m pip install --upgrade pip || true
"$INSTALL_DIR/.venv/bin/python" -m pip install -r "$INSTALL_DIR/requirements.txt" || \
    "$INSTALL_DIR/.venv/bin/python" -m pip install psutil zeroconf || true
if [[ "$IS_ANDROID" != "1" ]]; then
    "$INSTALL_DIR/.venv/bin/python" -m pip install pywebview==6.2.1 pystray==0.19.5 || \
        "$INSTALL_DIR/.venv/bin/python" -m pip install pywebview pystray || \
        echo "  [warn] pywebview/pystray skipped; PASADHI Work will open cleanly in your browser."
    if [[ "$OS" == "linux" ]]; then
        if ! "$INSTALL_DIR/.venv/bin/python" -c "import gi; gi.require_version('Gtk','3.0')" >/dev/null 2>&1; then
            "$INSTALL_DIR/.venv/bin/python" -m pip install PyGObject pycairo || \
                echo "  [warn] PyGObject/pycairo skipped (PASADHI Work will auto-use Qt or your system browser)."
        fi
    fi
fi

step "5/8 Compiling native Polyglot Hybrid Number-System engines (Rust, C++20, Go PQC)"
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
    if [[ "$IS_ANDROID" == "1" ]]; then
        cp -f "$PQC_BIN_DIR/pasadhi-pqc-${OS}-${ARCH}" "$PQC_BIN_DIR/pasadhi-pqc-android-${ARCH}"
        chmod 755 "$PQC_BIN_DIR/pasadhi-pqc-android-${ARCH}"
    fi
)

step "6/8 Creating ready-to-run launchers"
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

step "7/8 Running native engine self-tests & CLI smoke check"
"$NATIVE_BIN_DIR/pasadhi-core-${OS}-${ARCH}" version
"$NATIVE_BIN_DIR/pasadhi-core-${OS}-${ARCH}" sexa-split --workers 12
"$NATIVE_BIN_DIR/pasadhi-kernel-${OS}-${ARCH}" self-test
"$INSTALL_DIR/.venv/bin/python" "$INSTALL_DIR/pasadhi_run.py" cli --help >/dev/null

step "8/8 Desktop shortcut & system Startup setup"
CREATED_DESKTOP=0
CREATED_STARTUP=0
ICON_PATH="$INSTALL_DIR/brand/pasadhi-256.png"
if [[ ! -f "$ICON_PATH" ]]; then
    ICON_PATH="$INSTALL_DIR/brand/logo-light-transparent.png"
fi

install_linux_icon_theme() {
    if [[ ! -f "$ICON_PATH" ]]; then
        return
    fi
    local data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
    mkdir -p "$data_home/icons/hicolor/256x256/apps" "$data_home/pixmaps"
    cp -f "$ICON_PATH" "$data_home/icons/hicolor/256x256/apps/pasadhi-work.png"
    cp -f "$ICON_PATH" "$data_home/pixmaps/pasadhi-work.png"
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$data_home/icons/hicolor" >/dev/null 2>&1 || true
    fi
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$data_home/applications" >/dev/null 2>&1 || true
    fi
}

write_linux_desktop_entry() {
    local out_file="$1"
    local autostart_flag="${2:-0}"
    mkdir -p "$(dirname "$out_file")"
    {
        echo "[Desktop Entry]"
        echo "Version=1.0"
        echo "Type=Application"
        echo "Name=PASADHI Work"
        echo "Comment=Sovereign Offline AI & Virtual Distributed Compute"
        echo "Exec=\"$INSTALL_DIR/start-pasadhi.sh\""
        echo "Path=$INSTALL_DIR"
        if [[ -f "$ICON_PATH" ]]; then
            echo "Icon=$ICON_PATH"
        else
            echo "Icon=pasadhi-work"
        fi
        echo "StartupWMClass=pasadhi-work"
        echo "Terminal=false"
        echo "Categories=Development;Utility;Network;"
        echo "StartupNotify=true"
        if [[ "$autostart_flag" == "1" ]]; then
            echo "X-GNOME-Autostart-enabled=true"
        fi
    } > "$out_file"
    chmod 755 "$out_file"
}

if [[ "$IS_ANDROID" == "1" ]]; then
    if ask_yes_no "Create an Android Home Screen shortcut (Termux:Widget) for PASADHI Work?" "$DESKTOP_SHORTCUT_OPT"; then
        mkdir -p "$HOME/.shortcuts" "$HOME/.shortcuts/icons"
        SHORTCUT_FILE="$HOME/.shortcuts/PASADHI Work"
        cat > "$SHORTCUT_FILE" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
set -e
"$INSTALL_DIR/start-pasadhi.sh" --android || "$INSTALL_DIR/start-pasadhi.sh" --browser
EOF
        chmod 700 "$SHORTCUT_FILE"
        if [[ -f "$ICON_PATH" ]]; then
            cp -f "$ICON_PATH" "$HOME/.shortcuts/icons/PASADHI Work.png"
        fi
        CREATED_DESKTOP=1
        echo "  [ok] Android Home Screen shortcut created: $SHORTCUT_FILE (add via Termux:Widget)"
    else
        echo "  [skip] Android Home Screen shortcut not created."
    fi

    if ask_yes_no "Add PASADHI Work to Android Startup on boot (Termux:Boot)?" "$STARTUP_OPT"; then
        mkdir -p "$HOME/.termux/boot"
        BOOT_FILE="$HOME/.termux/boot/start-pasadhi.sh"
        cat > "$BOOT_FILE" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock
nohup "$INSTALL_DIR/start-pasadhi.sh" --no-browser >> "$HOME/.pasadhi-boot.log" 2>&1 &
EOF
        chmod 700 "$BOOT_FILE"
        CREATED_STARTUP=1
        echo "  [ok] Android Startup script created: $BOOT_FILE (runs on boot via Termux:Boot)"
    else
        echo "  [skip] Android Startup script not created."
    fi
elif [[ "$OS" == "linux" ]]; then
    install_linux_icon_theme
    if ask_yes_no "Create a Desktop shortcut for PASADHI Work?" "$DESKTOP_SHORTCUT_OPT"; then
        DESKTOP_DIR=""
        if command -v xdg-user-dir >/dev/null 2>&1; then
            DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
        fi
        if [[ -z "$DESKTOP_DIR" || "$DESKTOP_DIR" == "$HOME" ]]; then
            DESKTOP_DIR="$HOME/Desktop"
        fi
        mkdir -p "$DESKTOP_DIR"
        DESKTOP_FILE="$DESKTOP_DIR/pasadhi-work.desktop"
        write_linux_desktop_entry "$DESKTOP_FILE" 0
        if command -v gio >/dev/null 2>&1; then
            gio set "$DESKTOP_FILE" metadata::trusted true 2>/dev/null || true
        fi
        APP_MENU_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/applications/pasadhi-work.desktop"
        write_linux_desktop_entry "$APP_MENU_FILE" 0
        install_linux_icon_theme
        CREATED_DESKTOP=1
        echo "  [ok] Desktop shortcut created: $DESKTOP_FILE"
        echo "  [ok] App menu entry created  : $APP_MENU_FILE"
    else
        echo "  [skip] Desktop shortcut not created."
    fi

    if ask_yes_no "Add PASADHI Work to Linux Startup (auto-start on login)?" "$STARTUP_OPT"; then
        AUTOSTART_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/pasadhi-work.desktop"
        write_linux_desktop_entry "$AUTOSTART_FILE" 1
        CREATED_STARTUP=1
        echo "  [ok] Linux Startup entry created: $AUTOSTART_FILE"
    else
        echo "  [skip] Linux Startup entry not created."
    fi
elif [[ "$OS" == "darwin" ]]; then
    if ask_yes_no "Create a Desktop & Applications shortcut for PASADHI Work?" "$DESKTOP_SHORTCUT_OPT"; then
        MAC_APP="$HOME/Applications/PASADHI Work.app"
        mkdir -p "$MAC_APP/Contents/MacOS" "$MAC_APP/Contents/Resources" "$HOME/Desktop"
        cat > "$MAC_APP/Contents/MacOS/PASADHI Work" <<EOF
#!/usr/bin/env bash
exec "$INSTALL_DIR/start-pasadhi.sh" "\$@"
EOF
        chmod 755 "$MAC_APP/Contents/MacOS/PASADHI Work"
        MAC_ICON_SRC="$INSTALL_DIR/brand/pasadhi-512.png"
        if [[ ! -f "$MAC_ICON_SRC" ]]; then
            MAC_ICON_SRC="$ICON_PATH"
        fi
        if [[ -f "$MAC_ICON_SRC" ]] && command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
            ICONSET_DIR="$(mktemp -d)/AppIcon.iconset"
            mkdir -p "$ICONSET_DIR"
            for sz in 16 32 64 128 256 512; do
                sips -z "$sz" "$sz" "$MAC_ICON_SRC" --out "$ICONSET_DIR/icon_${sz}x${sz}.png" >/dev/null 2>&1 || true
                dbl=$((sz * 2))
                sips -z "$dbl" "$dbl" "$MAC_ICON_SRC" --out "$ICONSET_DIR/icon_${sz}x${sz}@2x.png" >/dev/null 2>&1 || true
            done
            iconutil -c icns "$ICONSET_DIR" -o "$MAC_APP/Contents/Resources/AppIcon.icns" >/dev/null 2>&1 || true
            rm -rf "$(dirname "$ICONSET_DIR")"
        fi
        "$INSTALL_DIR/.venv/bin/python" - "$MAC_APP/Contents/Info.plist" <<'PYEOF'
import pathlib, plistlib, sys
data = {
    "CFBundleName": "PASADHI Work",
    "CFBundleDisplayName": "PASADHI Work",
    "CFBundleIdentifier": "th.co.campong.pasadhi.work",
    "CFBundleVersion": "1.1.4",
    "CFBundleShortVersionString": "1.1.4",
    "CFBundleExecutable": "PASADHI Work",
    "CFBundleIconFile": "AppIcon",
    "CFBundlePackageType": "APPL",
    "NSHighResolutionCapable": True,
}
with pathlib.Path(sys.argv[1]).open("wb") as fh:
    plistlib.dump(data, fh)
PYEOF
        ln -sfn "$MAC_APP" "$HOME/Desktop/PASADHI Work.app"
        CREATED_DESKTOP=1
        echo "  [ok] macOS App bundle created : $MAC_APP"
        echo "  [ok] macOS Desktop shortcut   : $HOME/Desktop/PASADHI Work.app"
    else
        echo "  [skip] macOS Desktop shortcut not created."
    fi

    if ask_yes_no "Add PASADHI Work to macOS Startup (LaunchAgent on login)?" "$STARTUP_OPT"; then
        LAUNCH_DIR="$HOME/Library/LaunchAgents"
        LOG_DIR="$HOME/Library/Logs"
        mkdir -p "$LAUNCH_DIR" "$LOG_DIR"
        PLIST_PATH="$LAUNCH_DIR/co.th.campong.pasadhi.work.plist"
        "$INSTALL_DIR/.venv/bin/python" - "$PLIST_PATH" "$INSTALL_DIR/start-pasadhi.sh" "$INSTALL_DIR" "$LOG_DIR/pasadhi-work.log" <<'PYEOF'
import pathlib, plistlib, sys
plist_path, start_sh, work_dir, log_path = sys.argv[1:5]
data = {
    "Label": "co.th.campong.pasadhi.work",
    "ProgramArguments": ["/bin/bash", start_sh],
    "WorkingDirectory": work_dir,
    "RunAtLoad": True,
    "StandardOutPath": log_path,
    "StandardErrorPath": log_path,
}
with pathlib.Path(plist_path).open("wb") as fh:
    plistlib.dump(data, fh)
PYEOF
        launchctl unload "$PLIST_PATH" 2>/dev/null || true
        launchctl bootstrap "gui/$(id -u)" "$PLIST_PATH" 2>/dev/null || launchctl load "$PLIST_PATH" 2>/dev/null || true
        CREATED_STARTUP=1
        echo "  [ok] macOS LaunchAgent Startup created: $PLIST_PATH"
    else
        echo "  [skip] macOS Startup LaunchAgent not created."
    fi
fi

echo ""
echo "=========================================================="
echo "  PASADHI v1.1.4 is installed and verified!"
echo "  Location : $INSTALL_DIR"
echo "  Run GUI  : $INSTALL_DIR/start-pasadhi.sh"
echo "  Browser  : $INSTALL_DIR/start-pasadhi.sh --browser"
echo "  Run CLI  : $INSTALL_DIR/start-pasadhi-cli.sh --help"
if [[ "$CREATED_DESKTOP" == "1" ]]; then
    echo "  Desktop  : Shortcut created"
fi
if [[ "$CREATED_STARTUP" == "1" ]]; then
    echo "  Startup  : Auto-start enabled"
fi
echo "=========================================================="

if [[ "$LAUNCH" == "1" ]]; then
    exec "$INSTALL_DIR/start-pasadhi.sh"
fi
