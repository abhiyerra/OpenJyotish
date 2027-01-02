# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller bundle: JyotishRaksa GUI (windowed) + CLI (console).

Build on the target OS (binaries are platform-specific); CI builds Linux:
    uv run --with pyinstaller pyinstaller packaging/JyotishRaksa.spec
"""

import os
import sys

# Spec-relative paths: bare relative paths resolve against the spec file's
# own directory, so anchor everything at the repo root (SPECPATH is the
# spec file's directory, provided by PyInstaller — __file__ is undefined).
ROOT = os.path.dirname(os.path.abspath(SPECPATH))

block_cipher = None

# ui/assets carries the bundled OFL glyph fonts (no system-font lookup).
_wanted_datas = [
    (os.path.join(ROOT, "jhcore", "ephe"), "jhcore/ephe"),
    (os.path.join(ROOT, "src", "jhora", "data"), "jhora/data"),
    (os.path.join(ROOT, "src", "jhora", "ui", "assets"), "jhora/ui/assets"),
]
datas = []
for _src, _dst in _wanted_datas:
    if os.path.exists(_src):
        datas.append((_src, _dst))
    else:
        print(f"WARNING: bundle data missing, skipping: {_src} "
              f"(ephemeris is downloaded in CI; see download_ephe.sh)")

binaries = []
hiddenimports = []
excludes = ["tests", "tkinter", "unittest", "pydoc", "doctest"]

gui_analysis = Analysis(
    [os.path.join(ROOT, "packaging", "gui_main.py")],
    pathex=[os.path.join(ROOT, "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    excludes=excludes,
    noarchive=False,
)
cli_analysis = Analysis(
    [os.path.join(ROOT, "src", "jhora", "__main__.py")],
    pathex=[os.path.join(ROOT, "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    excludes=excludes,
    noarchive=False,
)

gui_pyz = PYZ(gui_analysis.pure, gui_analysis.zipped_data, cipher=block_cipher)
cli_pyz = PYZ(cli_analysis.pure, cli_analysis.zipped_data, cipher=block_cipher)

gui_exe = EXE(
    gui_pyz, gui_analysis.scripts, [],
    exclude_binaries=True,
    name="JyotishRaksa",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)
# The GUI is "JyotishRaksa"; on a case-insensitive filesystem (macOS by
# default) a CLI named "jyotishraksa" would overwrite it in the same
# folder, so only case-sensitive Linux gets the plain name.
cli_name = "jyotishraksa" if sys.platform.startswith("linux") \
    else "jyotishraksa-cli"
cli_exe = EXE(
    cli_pyz, cli_analysis.scripts, [],
    exclude_binaries=True,
    name=cli_name,
    debug=False,
    strip=False,
    upx=False,
    console=True,
)

coll = COLLECT(
    gui_exe, cli_exe,
    gui_analysis.binaries, cli_analysis.binaries,
    gui_analysis.datas, cli_analysis.datas,
    strip=False,
    upx=False,
    name="JyotishRaksa",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="JyotishRaksa.app",
        icon=None,
        bundle_identifier="com.jyotishraksa.app",
        info_plist={
            "NSHighResolutionCapable": "True",
            "LSMinimumSystemVersion": "11.0",
        },
    )
