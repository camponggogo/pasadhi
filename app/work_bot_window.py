"""Standalone Floating Desktop Window for an Independent PASADHI Bot App.

Runs as a completely separate OS process floating outside the main PASADHI Work window
(always-on-top, frameless, draggable, compact mascot widget) with automatic browser
app-window fallback when pywebview is unavailable.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import webbrowser


def launch_floating_window(url: str, title: str = 'PASADHI Bot', width: int = 340, height: int = 440) -> None:
    clean_w = max(260, min(600, int(width or 340)))
    clean_h = max(320, min(720, int(height or 440)))
    try:
        import webview  # type: ignore

        kwargs = {
            'title': title,
            'url': url,
            'width': clean_w,
            'height': clean_h,
            'resizable': True,
            'frameless': True,
            'easy_drag': True,
            'on_top': True,
        }
        try:
            webview.create_window(**kwargs, transparent=True)
        except TypeError:
            webview.create_window(**kwargs)
        webview.start(debug=False)
        return
    except Exception:
        pass

    # Fallback: launch compact Chrome/Edge standalone --app window (still floats outside main app!)
    for browser in ('chrome', 'msedge', 'chromium', 'google-chrome', 'brave'):
        exe = shutil.which(browser)
        if not exe and sys.platform == 'win32':
            for cand in (
                r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            ):
                if browser in cand.lower():
                    import os
                    if os.path.isfile(cand):
                        exe = cand
                        break
        if exe:
            try:
                subprocess.Popen(
                    [exe, f'--app={url}', f'--window-size={clean_w},{clean_h}'],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except OSError:
                continue
    webbrowser.open(url)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description='Launch an independent floating PASADHI Bot window.')
    parser.add_argument('--url', required=True, help='Loopback bot UI URL with session token')
    parser.add_argument('--title', default='PASADHI Bot')
    parser.add_argument('--width', type=int, default=340)
    parser.add_argument('--height', type=int, default=440)
    args = parser.parse_args(argv)
    if not args.url.startswith('http://127.0.0.1:'):
        raise SystemExit('Only loopback PASADHI URLs are permitted')
    launch_floating_window(args.url, title=args.title, width=args.width, height=args.height)


if __name__ == '__main__':
    main()
