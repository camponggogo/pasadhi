#!/usr/bin/env bash
# PASADHI Android (Termux) Home Screen Shortcut & Startup Setup
# Creates:
#   - Home Screen shortcut via Termux:Widget (~/.shortcuts/PASADHI Work)
#   - Boot auto-start via Termux:Boot (~/.termux/boot/start-pasadhi.sh)
#
# Optional env overrides:
#   PASADHI_DESKTOP_SHORTCUT="ask|1|0" PASADHI_STARTUP="ask|1|0"

set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP_SHORTCUT_OPT="${PASADHI_DESKTOP_SHORTCUT:-ask}"
STARTUP_OPT="${PASADHI_STARTUP:-ask}"

if [[ -x "$DIR/start-pasadhi.sh" ]]; then
    LAUNCH_GUI="\"$DIR/start-pasadhi.sh\" --android || \"$DIR/start-pasadhi.sh\" --browser"
    LAUNCH_BG="\"$DIR/start-pasadhi.sh\" --no-browser"
elif [[ -f "$DIR/pasadhi-work.sh" ]]; then
    LAUNCH_GUI="sh \"$DIR/pasadhi-work.sh\""
    LAUNCH_BG="sh \"$DIR/pasadhi.sh\""
else
    echo "Error: run this script inside your PASADHI directory." >&2
    exit 1
fi

ICON_PATH=""
for candidate in \
    "$DIR/brand/pasadhi-256.png" \
    "$DIR/brand/pasadhi-512.png" \
    "$DIR/pasadhi/app/work_ui/pasadhi-256.png" \
    "$DIR/brand/logo-light-transparent.png" \
    "$DIR/pasadhi/app/work_ui/logo-light-transparent.png"; do
    if [[ -f "$candidate" ]]; then
        ICON_PATH="$candidate"
        break
    fi
done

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

if ask_yes_no "Create an Android Home Screen shortcut (Termux:Widget) for PASADHI Work?" "$DESKTOP_SHORTCUT_OPT"; then
    mkdir -p "$HOME/.shortcuts" "$HOME/.shortcuts/icons"
    SHORTCUT_FILE="$HOME/.shortcuts/PASADHI Work"
    cat > "$SHORTCUT_FILE" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
set -e
$LAUNCH_GUI
EOF
    chmod 700 "$SHORTCUT_FILE"
    if [[ -n "$ICON_PATH" ]]; then
        cp -f "$ICON_PATH" "$HOME/.shortcuts/icons/PASADHI Work.png"
    fi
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
nohup $LAUNCH_BG >> "$HOME/.pasadhi-boot.log" 2>&1 &
EOF
    chmod 700 "$BOOT_FILE"
    echo "  [ok] Android Startup script created: $BOOT_FILE (runs on boot via Termux:Boot)"
else
    echo "  [skip] Android Startup script not created."
fi
