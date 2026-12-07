"""Platform window for the PASADHI loopback application."""
import ctypes
import inspect
import os
from pathlib import Path
import shutil
import subprocess
import sys
from threading import Event, Lock, Thread

from .work_gui import ICON_ICO, ICON_PNG, LOGO

WINDOWS_APP_USER_MODEL_ID = 'th.co.campong.pasadhi.work'
LINUX_APP_ID = 'pasadhi-work'


def _set_windows_app_id():
    """Assign an explicit AppUserModelID so Windows Taskbar uses PASADHI's own icon instead of python.exe."""
    if sys.platform != 'win32':
        return False
    try:
        shell32 = ctypes.WinDLL('shell32', use_last_error=True)
        shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [ctypes.c_wchar_p]
        shell32.SetCurrentProcessExplicitAppUserModelID.restype = ctypes.c_long
        return shell32.SetCurrentProcessExplicitAppUserModelID(WINDOWS_APP_USER_MODEL_ID) == 0
    except Exception:
        return False


def _windows_apply_hwnd_icon(hwnd_int, ico_path):
    """Apply small (titlebar) and big (Taskbar/Alt+Tab) HICON directly to the Win32 HWND."""
    if sys.platform != 'win32' or not ico_path or not Path(ico_path).is_file():
        return False
    try:
        from ctypes import wintypes

        user32 = ctypes.WinDLL('user32', use_last_error=True)
        user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                      ctypes.c_int, ctypes.c_int, wintypes.UINT]
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.SendMessageW.restype = ctypes.c_ssize_t

        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1

        hwnd = wintypes.HWND(hwnd_int)
        ico_str = str(Path(ico_path))
        big_icon = user32.LoadImageW(None, ico_str, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
        small_icon = user32.LoadImageW(None, ico_str, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        applied = False
        if big_icon:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big_icon)
            applied = True
        if small_icon:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small_icon)
            applied = True
        return applied
    except Exception:
        return False


def _load_winforms_icon():
    """Load the PASADHI app icon as a .NET System.Drawing.Icon for WinForms taskbar & tray."""
    from System.Drawing import Bitmap, Icon

    if ICON_ICO.is_file():
        try:
            return Icon(str(ICON_ICO))
        except Exception:
            pass
    for png_path in (ICON_PNG, LOGO):
        if png_path.is_file():
            try:
                bmp = Bitmap(str(png_path))
                try:
                    return Icon.FromHandle(bmp.GetHicon())
                finally:
                    bmp.Dispose()
            except Exception:
                pass
    return Icon.ExtractAssociatedIcon(sys.executable)


def _webview_start_options(webview, windows, mac, linux_gui):
    """Pass only backend-compatible bundled icons into the native UI thread."""
    options = {'gui': 'edgechromium' if windows else linux_gui}
    if 'icon' not in inspect.signature(webview.start).parameters:
        return options
    if windows:
        # WinForms constructs System.Drawing.Icon, which rejects PNG even when
        # the same PNG works in pystray or Bitmap.GetHicon(). Never pass it here.
        try:
            from PIL import Image
            with Image.open(ICON_ICO) as image:
                if image.format != 'ICO':
                    return options
                image.load()
            options['icon'] = str(ICON_ICO)
        except (OSError, ValueError, ImportError):
            # Optional branding must not prevent opening the application.
            pass
    elif not mac:
        candidate = ICON_PNG if ICON_PNG.is_file() else LOGO
        if candidate.is_file():
            options['icon'] = str(candidate)
    # macOS uses its bundled/dock icon, not the Linux PNG startup parameter.
    return options


def _sync_windows_shortcut_icons():
    """Upgrade existing PASADHI Work.lnk shortcuts that still lack pasadhi.ico (zero-cost if already set)."""
    if sys.platform != 'win32' or not ICON_ICO.is_file():
        return
    ico_marker = b'p\x00a\x00s\x00a\x00d\x00h\x00i\x00.\x00i\x00c\x00o\x00'
    appdata = Path(os.environ.get('APPDATA', ''))
    userprofile = Path(os.environ.get('USERPROFILE', ''))
    candidates = [
        userprofile / 'Desktop' / 'PASADHI Work.lnk',
        appdata / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'PASADHI Work.lnk',
        appdata / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Startup' / 'PASADHI Work.lnk',
    ]
    stale = []
    for lnk in candidates:
        try:
            if lnk.is_file() and ico_marker not in lnk.read_bytes().lower():
                stale.append(str(lnk))
        except OSError:
            continue
    if not stale:
        return

    def _patch():
        ps = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
        if not ps.is_file():
            return
        env = dict(os.environ)
        env['PASADHI_ICON_ICO'] = str(ICON_ICO)
        env['PASADHI_LNK_LIST'] = '\n'.join(stale)
        script = (
            "$ico = $env:PASADHI_ICON_ICO; "
            "$wsh = New-Object -ComObject WScript.Shell; "
            "foreach ($p in ($env:PASADHI_LNK_LIST -split \"`n\")) { "
            "  if ($p -and (Test-Path $p)) { "
            "    $s = $wsh.CreateShortcut($p); "
            "    if ($s.TargetPath -match 'pasadhi') { $s.IconLocation = \"$ico,0\"; $s.Save() } "
            "  } "
            "}"
        )
        try:
            subprocess.run(
                [str(ps), '-NoProfile', '-NonInteractive', '-Command', script],
                env=env,
                capture_output=True,
                timeout=10,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
        except Exception:
            pass

    Thread(target=_patch, name='pasadhi-shortcut-icon', daemon=True).start()


def _sync_linux_xdg_icon():
    """Ensure the XDG hicolor icon & existing .desktop entries match pasadhi-work across GNOME/KDE/XFCE."""
    if not sys.platform.startswith('linux'):
        return
    src = ICON_PNG if ICON_PNG.is_file() else LOGO
    if not src.is_file():
        return
    data_home = Path(os.environ.get('XDG_DATA_HOME') or (Path.home() / '.local' / 'share'))
    config_home = Path(os.environ.get('XDG_CONFIG_HOME') or (Path.home() / '.config'))
    for dest in (
        data_home / 'icons' / 'hicolor' / '256x256' / 'apps' / f'{LINUX_APP_ID}.png',
        data_home / 'pixmaps' / f'{LINUX_APP_ID}.png',
    ):
        try:
            if not dest.is_file() or dest.stat().st_size != src.stat().st_size:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
        except OSError:
            pass

    # Upgrade any existing pasadhi-work.desktop entry so taskbar/dock binds StartupWMClass & crisp square icon.
    for entry in (
        data_home / 'applications' / f'{LINUX_APP_ID}.desktop',
        Path.home() / 'Desktop' / f'{LINUX_APP_ID}.desktop',
        config_home / 'autostart' / f'{LINUX_APP_ID}.desktop',
    ):
        try:
            if not entry.is_file() or entry.is_symlink():
                continue
            text = entry.read_text(encoding='utf-8')
            changed = False
            if 'StartupWMClass=' not in text:
                text = text.rstrip('\n') + f'\nStartupWMClass={LINUX_APP_ID}\n'
                changed = True
            if 'logo-light-transparent.png' in text and ICON_PNG.is_file():
                text = text.replace('logo-light-transparent.png', ICON_PNG.name)
                changed = True
            if changed:
                entry.write_text(text, encoding='utf-8', newline='\n')
        except OSError:
            continue


def _set_macos_dock_icon():
    """Set the macOS Dock / Application Bar icon from PASADHI's square PNG."""
    if sys.platform != 'darwin':
        return False
    src = ICON_PNG if ICON_PNG.is_file() else LOGO
    if not src.is_file():
        return False
    try:
        from AppKit import NSApplication, NSImage

        app = NSApplication.sharedApplication()
        img = NSImage.alloc().initWithContentsOfFile_(str(src))
        if img is not None:
            app.setApplicationIconImage_(img)
            return True
    except Exception:
        pass
    return False


def windows_glass(window):
    """Request system acrylic and rounded corners on Windows 11."""
    if sys.getwindowsversion().build < 22621:
        return False
    from ctypes import wintypes
    dwm = ctypes.WinDLL('dwmapi')
    hwnd = wintypes.HWND(window.native.Handle.ToInt64())

    def attribute(key, value):
        number = ctypes.c_int(value)
        return dwm.DwmSetWindowAttribute(hwnd, key, ctypes.byref(number), ctypes.sizeof(number)) == 0

    attribute(33, 2)  # DWMWA_WINDOW_CORNER_PREFERENCE / DWMWCP_ROUND
    acrylic = attribute(38, 3)  # DWMWA_SYSTEMBACKDROP_TYPE / DWMSBT_TRANSIENTWINDOW
    if acrylic:
        margins = (ctypes.c_int * 4)(-1, -1, -1, -1)
        acrylic = dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins)) == 0
    return acrylic


def _detect_linux_gui():
    """Return an available Linux pywebview backend ('gtk' or 'qt') or raise RuntimeError."""
    if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        raise RuntimeError('No Linux display server detected (DISPLAY/WAYLAND_DISPLAY unset)')

    # 1. Prefer GTK + WebKit2 when PyGObject and WebKit2 typelibs are actually usable.
    try:
        import gi
        gi.require_version('Gtk', '3.0')
        for wk_version in ('4.1', '4.0'):
            try:
                gi.require_version('WebKit2', wk_version)
                from gi.repository import Gtk, WebKit2  # noqa: F401
                os.environ.setdefault('WEBKIT_DISABLE_DMABUF_RENDERER', '1')
                return 'gtk'
            except (ValueError, ImportError):
                continue
    except Exception:
        pass

    # 2. Fall back to Qt WebEngine (common on KDE Plasma / CachyOS / Arch / Fedora KDE).
    for qt_module in (
        'PyQt6.QtWebEngineWidgets',
        'PySide6.QtWebEngineWidgets',
        'PyQt5.QtWebEngineWidgets',
        'qtpy.QtWebEngineWidgets',
    ):
        try:
            __import__(qt_module)
            return 'qt'
        except Exception:
            continue

    raise RuntimeError(
        'Neither GTK WebKit2 (PyGObject + webkit2gtk) nor Qt WebEngine (PyQt/PySide) '
        'is available in this Python environment'
    )


def _configure_linux_app_icon(linux_gui):
    """Set default GTK/Qt application icon and WM class so Linux taskbars match pasadhi-work.desktop."""
    icon_file = ICON_PNG if ICON_PNG.is_file() else LOGO
    if not icon_file.is_file():
        return
    if linux_gui == 'gtk':
        try:
            from gi.repository import GLib, Gtk

            GLib.set_prgname(LINUX_APP_ID)
            GLib.set_application_name('PASADHI Work')
            Gtk.Window.set_default_icon_from_file(str(icon_file))
        except Exception:
            pass


def _apply_qt_window_icon(window):
    """Apply QIcon & desktopFileName on Qt backends (KDE Plasma / CachyOS taskbar)."""
    icon_file = ICON_PNG if ICON_PNG.is_file() else LOGO
    if not icon_file.is_file():
        return
    for qt_gui_mod, qt_widgets_mod in (
        ('PyQt6.QtGui', 'PyQt6.QtWidgets'),
        ('PySide6.QtGui', 'PySide6.QtWidgets'),
        ('PyQt5.QtGui', 'PyQt5.QtWidgets'),
        ('qtpy.QtGui', 'qtpy.QtWidgets'),
    ):
        try:
            QIcon = __import__(qt_gui_mod, fromlist=['QIcon']).QIcon
            QApplication = __import__(qt_widgets_mod, fromlist=['QApplication']).QApplication
            qicon = QIcon(str(icon_file))
            app = QApplication.instance()
            if app is not None:
                app.setWindowIcon(qicon)
                if hasattr(app, 'setDesktopFileName'):
                    app.setDesktopFileName(LINUX_APP_ID)
            native = getattr(window, 'native', None)
            if native is not None and hasattr(native, 'setWindowIcon'):
                native.setWindowIcon(qicon)
            return
        except Exception:
            continue


def show(server, link, title):
    import webview
    from webview.window import FixPoint

    windows = sys.platform == 'win32'
    mac = sys.platform == 'darwin'
    linux = sys.platform.startswith('linux')
    linux_gui = _detect_linux_gui() if linux else None
    min_width, min_height = 320, 320
    if windows:
        _set_windows_app_id()
        _sync_windows_shortcut_icons()
        os.environ['WEBVIEW2_DEFAULT_BACKGROUND_COLOR'] = '00000000'
    elif linux:
        _sync_linux_xdg_icon()
        _configure_linux_app_icon(linux_gui)
    elif mac:
        _set_macos_dock_icon()

    webview.settings['ALLOW_DOWNLOADS'] = True
    glass = '&glass=1' if not windows or sys.getwindowsversion().build >= 22621 else ''
    link = link.replace('/#', f'/?window=1{glass}#', 1)
    window = webview.create_window(title, link, width=1200, height=820, min_size=(min_width, min_height),
                                   transparent=not windows, vibrancy=mac, background_color='#efedf5',
                                   text_select=True, frameless=True, easy_drag=False)

    def closing():
        if server.state.thread and server.state.thread.is_alive():
            window.run_js("document.getElementById('status').textContent = 'รอให้งานปัจจุบันเสร็จก่อนปิดแอป'")
            return False
        return True

    native_tray = None

    def shown():
        from System import Action
        from System.Drawing import Color
        from System.Windows.Forms import ContextMenuStrip, NotifyIcon

        def reopen_windows(*_):
            window.native.Show()
            window.native.Activate()
            native_tray.Visible = False

        def apply():
            nonlocal native_tray
            app_icon = _load_winforms_icon()
            try:
                window.native.ShowIcon = True
                window.native.ShowInTaskbar = True
                window.native.Icon = app_icon
            except Exception:
                pass
            try:
                _windows_apply_hwnd_icon(window.native.Handle.ToInt64(), ICON_ICO)
            except Exception:
                pass
            native_tray = NotifyIcon()
            native_tray.Icon = app_icon
            native_tray.Text = 'PASADHI Work'
            menu = ContextMenuStrip()
            menu.Items.Add('เปิด PASADHI Work').Click += reopen_windows
            native_tray.ContextMenuStrip = menu
            native_tray.DoubleClick += reopen_windows
            if windows_glass(window):
                window.native.BackColor = Color.Black
                window.native.webview.DefaultBackgroundColor = Color.Transparent

        if window.native.IsHandleCreated:
            window.native.BeginInvoke(Action(apply))

    def shown_linux():
        if linux_gui == 'qt':
            _apply_qt_window_icon(window)

    window.events.closing += closing
    if windows:
        window.events.shown += shown
    elif linux:
        window.events.shown += shown_linux
    tray = None
    tray_ready = Event()

    def reopen(icon, _item):
        window.show()
        window.restore()
        icon.visible = False

    if not windows:
        try:
            import pystray
            from PIL import Image

            tray_src = ICON_PNG if ICON_PNG.is_file() else LOGO
            with Image.open(tray_src) as logo:
                image = logo.convert('RGBA')
            menu = pystray.Menu(pystray.MenuItem('เปิด PASADHI Work', reopen, default=True))
            tray = pystray.Icon('pasadhi-work', image, title, menu)
            tray.run_detached(setup=lambda _icon: tray_ready.set())
        except Exception:
            # Keep the window recoverable when the desktop has no tray backend.
            tray = None

    def minimize():
        if native_tray is not None:
            from System import Action

            def hide_windows():
                native_tray.Visible = True
                window.native.Hide()

            window.native.Invoke(Action(hide_windows))
            return
        if tray and tray_ready.wait(1):
            try:
                tray.visible = True
                window.hide()
                return
            except (OSError, RuntimeError):
                pass
        window.minimize()

    fullscreen = False
    window_lock = Lock()

    def toggle_fullscreen():
        nonlocal fullscreen
        with window_lock:
            window.toggle_fullscreen()
            fullscreen = not fullscreen
            return {'fullscreen': fullscreen}

    def resize(payload):
        with window_lock:
            if fullscreen:
                raise ValueError('ออกจากโหมดเต็มจอก่อนปรับขนาด')
            if not payload:
                return {'width': window.width, 'height': window.height}
            edge, width, height = (payload.get(key) for key in ('edge', 'width', 'height'))
            if (not isinstance(edge, str) or edge not in ('n', 'ne', 'e', 'se', 's', 'sw', 'w', 'nw')
                    or type(width) is not int or type(height) is not int
                    or not 0 < width <= 16384 or not 0 < height <= 16384):
                raise ValueError('ขนาดหน้าต่างหรือขอบที่เลือกไม่ถูกต้อง')
            horizontal = FixPoint.EAST if 'w' in edge else FixPoint.WEST
            vertical = FixPoint.SOUTH if 'n' in edge else FixPoint.NORTH
            window.resize(max(min_width, width), max(min_height, height), horizontal | vertical)
            return {'ok': True}

    server.on_fullscreen = toggle_fullscreen
    server.on_resize = resize
    server.on_minimize = minimize
    server.on_quit = window.destroy
    try:
        try:
            webview.start(**_webview_start_options(webview, windows, mac, linux_gui))
        except Exception as error:
            raise RuntimeError(f'Desktop window backend failed: {error}') from error
    finally:
        if native_tray is not None:
            native_tray.Dispose()
        if tray:
            try:
                tray.stop()
            except Exception:
                pass
