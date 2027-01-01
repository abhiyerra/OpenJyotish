"""Fonts that exist on every machine.

Asking Qt for a family that isn't installed ("sans-serif", "Segoe UI",
"Consolas", "Menlo", "Arial" on Linux…) makes it scan every installed font
to find a substitute and print "Populating font family aliases took N ms.
Replace uses of missing font family …". These helpers start from the
platform's own UI and fixed-width fonts and make sure the family is really
installed (some platforms, e.g. Qt's offscreen one or a bare Linux box,
report a generic "Sans Serif" that no font answers to), falling back to a
common installed family. Call them once a QGuiApplication exists.
"""

from functools import lru_cache
from typing import Iterable

from PyQt6.QtGui import QFont, QFontDatabase

_SANS = ("Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans",
         "Noto Sans", "Liberation Sans", "Cantarell", "Ubuntu",
         "Segoe UI")
_MONO = ("Menlo", "SF Mono", "Monaco", "DejaVu Sans Mono",
         "Noto Sans Mono", "Liberation Mono", "Ubuntu Mono", "Courier New",
         "Consolas")


def _pick(system: QFontDatabase.SystemFont, preferred: Iterable[str]) -> str:
    installed = set(QFontDatabase.families())
    family = QFontDatabase.systemFont(system).family()
    # Names starting with "." are macOS private system fonts: installed,
    # but not listed by families().
    if family in installed or family.startswith("."):
        return family
    for name in preferred:
        if name in installed:
            return name
    return sorted(installed)[0] if installed else family


@lru_cache(maxsize=None)
def ui_family() -> str:
    """Installed family of the UI font (also CSS-safe for Qt rich text)."""
    return _pick(QFontDatabase.SystemFont.GeneralFont, _SANS)


@lru_cache(maxsize=None)
def mono_family() -> str:
    """Installed family of the fixed-width font."""
    return _pick(QFontDatabase.SystemFont.FixedFont, _MONO)


def ui_font(point_size: float = 0, weight: QFont.Weight = None,
            italic: bool = False) -> QFont:
    """The platform's UI font, optionally resized / reweighted."""
    f = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    f.setFamily(ui_family())
    if point_size:
        f.setPointSizeF(float(point_size))
    if weight is not None:
        f.setWeight(weight)
    if italic:
        f.setItalic(True)
    return f


def mono_font(point_size: float = 0) -> QFont:
    """The platform's fixed-width font."""
    f = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    f.setFamily(mono_family())
    if point_size:
        f.setPointSizeF(float(point_size))
    return f
