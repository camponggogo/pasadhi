"""Native startup must not send a PNG to WinForms System.Drawing.Icon."""
from types import SimpleNamespace
from PIL import Image
import pytest
from pasadhi.app import work_window


def backend():
    def start(icon=None, **kwargs):pass
    return SimpleNamespace(start=start)


def test_windows_selects_real_ico():
    options = work_window._webview_start_options(backend(), True, False, None)
    assert options['gui'] == 'edgechromium'
    assert options['icon'] == str(work_window.ICON_ICO)
    with Image.open(options['icon']) as image:
        assert image.format == 'ICO'
        image.load()


@pytest.mark.parametrize('content', [None, b'broken icon', b'png'])
def test_missing_corrupt_or_disguised_png_never_reaches_winforms(tmp_path, monkeypatch, content):
    path = tmp_path / 'pasadhi.ico'
    if content == b'png':Image.new('RGBA', (32, 32)).save(path, format='PNG')
    elif content is not None:path.write_bytes(content)
    monkeypatch.setattr(work_window, 'ICON_ICO', path)
    assert 'icon' not in work_window._webview_start_options(backend(), True, False, None)


def test_linux_keeps_png_and_mac_uses_dock_icon():
    linux = work_window._webview_start_options(backend(), False, False, 'gtk')
    assert linux['icon'].endswith('.png') and linux['gui'] == 'gtk'
    assert 'icon' not in work_window._webview_start_options(backend(), False, True, None)


def test_older_webview_without_icon_parameter():
    def start(gui=None):pass
    assert work_window._webview_start_options(SimpleNamespace(start=start), True, False, None) == {'gui':'edgechromium'}
