"""AI narratives saved with a profile (jhora.io.narratives + GUI)."""

import os
import sys
import time
from datetime import date

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.io import narratives as ns
from jhora.io import profiles as ps
from jhora.io.profiles import Profile

YEARLY = ns.YEARLY


def _ravi(**kw):
    base = dict(name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
                second=20, tz="+0530", latitude=13.0827, longitude=80.2707,
                city="Chennai", sex="Male")
    base.update(kw)
    return Profile(**base)


# ── storage ──────────────────────────────────────────────────────────────

def test_save_get_replace_list_delete():
    pid = ps.save_profile(_ravi())
    assert ns.get_narrative(pid, YEARLY, 2027) is None
    ns.save_narrative(pid, YEARLY, 2027, "first", "claude-cli sonnet")
    n = ns.get_narrative(pid, YEARLY, 2027)
    assert (n.text, n.model, n.year) == ("first", "claude-cli sonnet", 2027)
    assert len(n.created_at) == 19
    ns.save_narrative(pid, YEARLY, 2027, "second")
    assert ns.get_narrative(pid, YEARLY, 2027).text == "second"
    ns.save_narrative(pid, YEARLY, 2028, "next year")
    assert [x.year for x in ns.list_narratives(pid)] == [2027, 2028]
    ns.delete_narratives(pid, YEARLY, 2027)
    assert [x.year for x in ns.list_narratives(pid, YEARLY)] == [2028]


def test_narratives_are_per_profile():
    a = ps.save_profile(_ravi(name="A"))
    b = ps.save_profile(_ravi(name="B"))
    ns.save_narrative(a, YEARLY, 2027, "for A")
    assert ns.get_narrative(b, YEARLY, 2027) is None


def test_deleting_profile_deletes_narratives():
    pid = ps.save_profile(_ravi())
    ns.save_narrative(pid, YEARLY, 2027, "text")
    ps.delete_profile(pid)
    assert ns.list_narratives(pid) == []


@pytest.mark.parametrize("change", [
    dict(name="Ravi K"), dict(city="Madras"), dict(sex="Female"),
    dict(type="organization"), dict(longitude=80.27070000001), dict(),
])
def test_cosmetic_resave_keeps_narratives(change):
    pid = ps.save_profile(_ravi())
    ns.save_narrative(pid, YEARLY, 2027, "kept")
    p = ps.get_profile(pid)
    for k, v in change.items():
        setattr(p, k, v)
    ps.save_profile(p)
    assert ns.get_narrative(pid, YEARLY, 2027).text == "kept"


@pytest.mark.parametrize("change", [
    dict(hour=18), dict(day=5), dict(tz="+0600"), dict(latitude=28.6),
    dict(longitude=77.2), dict(ayanamsa="raman"), dict(nodes="true"),
])
def test_birth_data_change_drops_narratives(change):
    pid = ps.save_profile(_ravi())
    ns.save_narrative(pid, YEARLY, 2027, "stale")
    p = ps.get_profile(pid)
    for k, v in change.items():
        setattr(p, k, v)
    ps.save_profile(p)
    assert ns.get_narrative(pid, YEARLY, 2027) is None


def test_legacy_blank_nodes_is_not_a_change():
    from jhora.core.database import get_db
    pid = ps.save_profile(_ravi())
    get_db().execute("UPDATE charts SET nodes = '' WHERE id = ?", (pid,))
    ns.save_narrative(pid, YEARLY, 2027, "kept")
    ps.save_profile(ps.get_profile(pid))
    assert ns.get_narrative(pid, YEARLY, 2027) is not None


# ── widget ───────────────────────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


class _Cfg:
    provider, model = "claude-cli", "sonnet"


class _Engine:
    config = _Cfg()

    def __init__(self, text="**Overview** saved year."):
        self.text, self.calls = text, 0

    def yearly_narrative(self, cd, facts, subject, individual,
                         on_token=None):
        self.calls += 1
        on_token(self.text)
        return self.text


def _wait(qapp, w):
    end = time.time() + 10
    while w.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def _widget(engine):
    from jhora.ui.yearly_horoscope_widget import YearlyHoroscopeWidget
    return YearlyHoroscopeWidget(today=lambda: date(2027, 1, 1),
                                 ai_engine_factory=lambda: engine)


def test_widget_saves_and_reloads_with_profile(qapp, ref_chart):
    pid = ps.save_profile(_ravi())
    engine = _Engine()
    w = _widget(engine)
    w.set_person("Ravi", ref_chart, profile_id=pid)
    w.generate_narrative()
    _wait(qapp, w)
    n = ns.get_narrative(pid, YEARLY, 2027)
    assert n.text == "**Overview** saved year."
    assert n.model == "claude-cli sonnet"
    assert w.narrative_note.text().startswith("Saved with the profile")
    assert "claude-cli sonnet" in w.narrative_note.text()

    fresh = _widget(_Engine("never called"))
    fresh.set_person("Ravi", ref_chart, profile_id=pid)
    assert "saved year." in fresh.narrative.toPlainText()
    assert fresh.ai_btn.text() == "✦ Regenerate"
    fresh.next_btn.click()
    assert "saved year." not in fresh.narrative.toPlainText()


def test_widget_without_profile_says_not_saved(qapp, ref_chart):
    w = _widget(_Engine())
    w.set_person("Ravi", ref_chart)
    w.generate_narrative()
    _wait(qapp, w)
    assert w.narrative_note.text().startswith("Not saved")


def test_attach_profile_keeps_written_narratives(qapp, ref_chart):
    w = _widget(_Engine())
    w.set_person("Ravi", ref_chart)
    w.generate_narrative()
    _wait(qapp, w)
    pid = ps.save_profile(_ravi())
    w.attach_profile(pid)
    assert ns.get_narrative(pid, YEARLY, 2027).text == \
        "**Overview** saved year."
    assert w.narrative_note.text().startswith("Saved with the profile")


def test_regenerate_replaces_saved(qapp, ref_chart):
    pid = ps.save_profile(_ravi())
    ns.save_narrative(pid, YEARLY, 2027, "old text")
    w = _widget(_Engine("new text"))
    w.set_person("Ravi", ref_chart, profile_id=pid)
    assert "old text" in w.narrative.toPlainText()
    w.ai_btn.click()
    _wait(qapp, w)
    assert ns.get_narrative(pid, YEARLY, 2027).text == "new text"


# ── main window ──────────────────────────────────────────────────────────

def _fill(win, name):
    from PyQt6.QtCore import QDate, QTime
    win.name_input.setText(name)
    win.date_input.setDate(QDate(1970, 4, 4))
    win.time_input.setTime(QTime(17, 48, 20))
    win.tz_input.setText("+0530")
    win.lat_input.setText("13.0827")
    win.lon_input.setText("80.2707")


def test_main_window_keeps_narrative_with_profile(qapp, monkeypatch):
    from jhora.ui.main_window import MainWindow
    engine = _Engine()
    win = MainWindow()
    try:
        monkeypatch.setattr(win.yearly_horoscope, "_ai_engine_factory",
                            lambda: engine)
        _fill(win, "Ravi")
        win._on_profile_save()
        pid = win._current_profile_id
        win._on_calculate()
        assert win._profile_id_for_chart(win.chart_data) == pid
        assert win.yearly_horoscope._profile_id == pid
        win.yearly_horoscope.generate_narrative()
        _wait(qapp, win.yearly_horoscope)
        assert ns.get_narrative(pid, YEARLY,
                                win.yearly_horoscope.year) is not None

        # Editing the time without saving: not the profile's chart.
        from PyQt6.QtCore import QTime
        win.time_input.setTime(QTime(9, 0, 0))
        win._on_calculate()
        assert win.yearly_horoscope._profile_id is None
    finally:
        win.close()
        win.deleteLater()


def test_saving_profile_after_writing_keeps_narrative(qapp, monkeypatch):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        monkeypatch.setattr(win.yearly_horoscope, "_ai_engine_factory",
                            lambda: _Engine())
        _fill(win, "Sita")
        win._on_calculate()
        win.yearly_horoscope.generate_narrative()
        _wait(qapp, win.yearly_horoscope)
        win._on_profile_save()
        pid = win._current_profile_id
        assert ns.get_narrative(pid, YEARLY,
                                win.yearly_horoscope.year) is not None
    finally:
        win.close()
        win.deleteLater()
