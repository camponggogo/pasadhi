"""Platform window for the PASADHI loopback application."""
import ctypes
import os
import sys
from threading import Event, Lock

from .work_gui import LOGO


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


def show(server, link, title):
    import webview
    from webview.window import FixPoint

    windows = sys.platform == 'win32'
    mac = sys.platform == 'darwin'
    linux = sys.platform.startswith('linux')
    linux_gui = _detect_linux_gui() if linux else None
    min_width, min_height = 320, 320
    if windows:
        os.environ['WEBVIEW2_DEFAULT_BACKGROUND_COLOR'] = '00000000'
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
        from System.Drawing import Color, Icon
        from System.Windows.Forms import ContextMenuStrip, NotifyIcon

        def reopen_windows(*_):
            window.native.Show()
            window.native.Activate()
            native_tray.Visible = False

        def apply():
            nonlocal native_tray
            native_tray = NotifyIcon()
            native_tray.Icon = Icon.ExtractAssociatedIcon(sys.executable)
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

    window.events.closing += closing
    if windows:
        window.events.shown += shown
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

            with Image.open(LOGO) as logo:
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
            webview.start(gui='edgechromium' if windows else linux_gui if linux else None)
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
