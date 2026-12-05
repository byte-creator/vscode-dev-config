"""Install the bundled fonts for the current OS user."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys

from environment import ROOT, Toolchain

FONT_DIR = ROOT / "fonts/JetBrainsMono"
FACES = {
    "Regular": "JetBrains Mono Regular",
    "Bold": "JetBrains Mono Bold",
    "Italic": "JetBrains Mono Italic",
    "BoldItalic": "JetBrains Mono Bold Italic",
}


def font_directory() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library/Fonts"
    if sys.platform == "win32":
        if not (data := os.environ.get("LOCALAPPDATA")):
            raise OSError("LOCALAPPDATA is unavailable")
        return Path(data) / "Microsoft/Windows/Fonts"
    if sys.platform.startswith("linux"):
        data = Path(os.environ.get("XDG_DATA_HOME", ""))
        if not data.is_absolute():
            data = Path.home() / ".local/share"
        return data / "fonts/vscode-dev-config"
    raise OSError(f"Unsupported font installation platform: {sys.platform}")


def register_windows_fonts(fonts: dict[str, Path]) -> None:
    import ctypes
    from ctypes import wintypes
    import winreg

    add_font = ctypes.WinDLL("gdi32", use_last_error=True).AddFontResourceW
    add_font.argtypes = (wintypes.LPCWSTR,)
    registry = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, registry, access=winreg.KEY_READ | winreg.KEY_WRITE) as key:
        for face, path in fonts.items():
            name = f"{face} (TrueType)"
            try:
                registered, _ = winreg.QueryValueEx(key, name)
            except FileNotFoundError:
                registered = None
            if registered != str(path):
                if not add_font(str(path)):
                    raise OSError(f"Windows could not load {path}")
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, str(path))


def install_fonts(tools: Toolchain) -> Path:
    directory = font_directory()
    directory.mkdir(parents=True, exist_ok=True)
    installed = {}
    for style, face in FACES.items():
        source = FONT_DIR / f"JetBrainsMono-{style}.ttf"
        destination = directory / f"vscode-dev-config-{source.name}"
        if not destination.is_file() or destination.read_bytes() != source.read_bytes():
            shutil.copyfile(source, destination)
        installed[face] = destination
    if sys.platform == "win32":
        register_windows_fonts(installed)
    elif sys.platform.startswith("linux") and tools.which("fc-cache"):
        tools.run("fc-cache", str(directory), check=True)
    return directory
