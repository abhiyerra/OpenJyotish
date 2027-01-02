"""No missing font families: Qt must never have to scan for a substitute.

Asking Qt for an uninstalled family ("sans-serif", "Segoe UI", "Consolas",
"Menlo", "Arial" on Linux) prints "Populating font family aliases took N ms.
Replace uses of missing font family …" and slows startup. Qt only warns
once per process, so the app-wide check runs in a fresh subprocess.
"""

import os
import subprocess
import sys
import textwrap

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_SCRIPT = textwrap.dedent('''
    import os, shutil, sys, tempfile
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    d = tempfile.mkdtemp()
    shutil.copy(os.path.join("data", "jhora.seed.db"), os.path.join(d, "j.db"))
    from jhora.core.database import set_db_path
    set_db_path(os.path.join(d, "j.db"))
    from PyQt6.QtCore import qInstallMessageHandler
    msgs = []
    qInstallMessageHandler(lambda mode, ctx, m: msgs.append(m))
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv[:1])
    from jhora.ui import theme
    theme.apply_theme(app)
    from jhora.ui.main_window import MainWindow
    w = MainWindow()
    w.resize(1300, 900)
    w.name_input.setText("T")
    w._on_calculate()
    for i in range(w.nav_list.count()):       # paint every page
        w.nav_list.setCurrentRow(i)
        app.processEvents()
        w.grab()
    from jhora.export.traditional import render_traditional_report
    render_traditional_report(w.chart_data, name="T")
    from jhora.ui.richtext import md_document
    w.yoga_summary.text.setHtml(md_document("**bold** and `code`\\n\\n```\\nx\\n```"))
    app.processEvents()
    w.yoga_summary.text.grab()
    bad = [m for m in msgs if "missing font family" in m]
    print("\\n".join(bad) if bad else "CLEAN")
    sys.exit(1 if bad else 0)
''')


def test_app_never_asks_for_a_missing_font_family():
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", _SCRIPT], cwd=REPO, env=env,
                         capture_output=True, text=True, timeout=240)
    assert out.returncode == 0, (out.stdout + out.stderr)[-2000:]
    assert "CLEAN" in out.stdout


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_families_are_installed(qapp):
    from PyQt6.QtGui import QFontDatabase
    from jhora.ui import fonts
    installed = set(QFontDatabase.families())
    for fam in (fonts.ui_family(), fonts.mono_family()):
        assert fam in installed or fam.startswith("."), fam
    assert fonts.ui_font().family() == fonts.ui_family()
    assert fonts.mono_font().family() == fonts.mono_family()


def test_ui_font_options(qapp):
    from PyQt6.QtGui import QFont
    from jhora.ui.fonts import ui_font
    f = ui_font(11, QFont.Weight.Bold, italic=True)
    assert f.pointSizeF() == 11 and f.weight() == QFont.Weight.Bold
    assert f.italic()


def test_rich_text_uses_installed_families(qapp):
    from jhora.ui import fonts
    from jhora.ui.richtext import md_document
    html = md_document("`code`\n\n```\nblock\n```")
    # Double-quoted: a single-quoted name would end the style='…'
    # attribute early and drop the font (Qt then falls back to "Monospace").
    assert f'font-family:"{fonts.ui_family()}"' in html
    assert f'font-family:"{fonts.mono_family()}"' in html
    import re
    for style in re.findall(r"style='([^']*)'", html):
        assert "font-family:" not in style or style.count('"') % 2 == 0
    for missing in ("Segoe UI", "Consolas", "sans-serif", "monospace"):
        assert missing not in html, missing


def test_no_hardcoded_missing_families_in_ui_code():
    """Guard against new QFont("sans-serif") / "Segoe UI" style calls."""
    import re
    bad = re.compile(r'QFont\(\s*"(sans-serif|Sans Serif|Segoe UI|Arial|'
                     r'Consolas|Menlo|Helvetica)"')
    hits = []
    for root in ("src/jhora/ui", "src/jhora/export"):
        for dirpath, _dirs, files in os.walk(os.path.join(REPO, root)):
            for name in files:
                if name.endswith(".py"):
                    path = os.path.join(dirpath, name)
                    with open(path, encoding="utf-8") as fh:
                        for n, line in enumerate(fh, 1):
                            if bad.search(line):
                                hits.append(f"{path}:{n}: {line.strip()}")
    assert not hits, "\n".join(hits)
