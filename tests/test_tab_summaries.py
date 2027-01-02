"""Strengths row summaries, Transits/Chakras summaries, Muhurta current
location and Date column, and Matchmaking with profiles."""

import json
import sys
import time

import pytest

from jhora.calc import tab_facts


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


class _Engine:
    class config:
        provider, model = "claude-cli", ""

    def __init__(self):
        self.calls = []

    def table_narrative(self, cd, facts, title, guidance="", subject="you",
                        individual=True, on_token=None, notify=None,
                        repair=True):
        self.calls.append((title, facts, repair))
        on_token(f"About {title}.")
        return f"About {title}."


def _wait(qapp, panel):
    end = time.time() + 10
    while panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def _window(engine):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    for p in (win.strength_summary, win.transit_summary, win.chakra_summary):
        p._ai_engine_factory = lambda: engine
    return win


def test_facts(ref_chart):
    t = tab_facts.transit_facts(ref_chart)
    assert "TRANSITS NOW" in t and "Saturn in " in t and "SAV" in t
    c = tab_facts.chakra_facts(ref_chart)
    assert c.startswith("REFERENCE (Janma) NAKSHATRA: ")
    assert "SARVATOBHADRA VEDHA" in c and "KOTA CHAKRA:" in c


def test_table_prompt_and_engine_repair_flag(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import table_prompt
    p = table_prompt(ref_chart, "ROW: x", "Shadbala", "Say more.",
                     max_context=8192)
    assert "COMPUTED SHADBALA" in p and "Say more." in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: "draft")
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: a + " (checked)")
    assert eng.table_narrative(ref_chart, "f", "T") == "draft (checked)"
    assert eng.table_narrative(ref_chart, "f", "T", repair=False) == "draft"


def test_strength_row_click(qapp):
    engine = _Engine()
    win = _window(engine)
    try:
        win.name_input.setText("Tester")
        win._on_calculate()
        win.shadbala_table.selectRow(0)
        _wait(qapp, win.strength_summary)
        title, facts, repair = engine.calls[-1]
        assert title == "Shadbala" and repair
        assert facts.startswith("TABLE: Shadbala")
        assert "ROW: Planet: " in facts and "NATAL PLACEMENT:" in facts
        win.bhava_bala_table.selectRow(2)
        _wait(qapp, win.strength_summary)
        assert "THE HOUSE:" in engine.calls[-1][1]
        win.karaka_table.selectRow(0)
        _wait(qapp, win.strength_summary)
        assert engine.calls[-1][0] == "Chara Karaka"
    finally:
        win.close()
        win.deleteLater()


def test_transit_and_chakra_summaries(qapp):
    engine = _Engine()
    win = _window(engine)
    try:
        win.name_input.setText("Tester")
        win._on_calculate()
        win.transit_ai_btn.click()
        _wait(qapp, win.transit_summary)
        title, facts, repair = engine.calls[-1]
        assert title == "current transits" and not repair
        assert "TRANSITS NOW" in facts
        win.chakra_ai_btn.click()
        _wait(qapp, win.chakra_summary)
        title, facts, repair = engine.calls[-1]
        assert "chakras" in title and not repair
        assert "SARVATOBHADRA VEDHA" in facts
    finally:
        win.close()
        win.deleteLater()


def test_muhurta_uses_current_location_and_date_column(qapp):
    import datetime
    from jhora.core.database import set_preference
    from jhora.ui.daily_planner_widget import LOCATION_PREF
    set_preference(LOCATION_PREF, json.dumps({
        "mode": "current", "city": "Berlin, Germany", "lat": "52.5200",
        "lon": "13.4050", "tz": "Europe/Berlin"}))
    engine = _Engine()
    win = _window(engine)
    try:
        win.name_input.setText("Tester")
        win._on_calculate()
        assert win.muhurta_city.text() == "Berlin, Germany"
        assert win.muhurta_lat.text() == "52.5200"
        assert win.muhurta_tz.text() == "Europe/Berlin"
        win._get_muhurta_inputs = lambda: (
            datetime.datetime(2026, 9, 3), 2.0, 52.52, 13.405)
        win._on_muhurta_find()
        t = win.muhurta_table
        assert t.horizontalHeaderItem(0).text() == "Date"
        assert t.horizontalHeaderItem(1).text() == "Time"
        assert t.item(0, 0).text() == "2026-09-03"
    finally:
        win.close()
        win.deleteLater()


def test_muhurta_without_current_location_uses_profile(qapp):
    win = _window(_Engine())
    try:
        win.name_input.setText("Tester")
        win._on_calculate()
        assert win.muhurta_lat.text() == win.lat_input.text()
    finally:
        win.close()
        win.deleteLater()


def test_matchmaking_girl_is_current_chart_boy_is_profile(qapp):
    from jhora.io import profiles as ps
    boy = ps.save_profile(ps.Profile(
        name="Ravi", year=1968, month=7, day=1, hour=9, minute=30,
        tz="+0530", latitude=13.08, longitude=80.27, sex="Male"))
    win = _window(_Engine())
    try:
        # Ravi, the only profile, opens as the current chart and is
        # therefore not offered as the boy; start a new chart instead.
        combo = win.kuta_boy_combo
        assert "Ravi  (Person)" not in [combo.itemText(i)
                                        for i in range(combo.count())]
        win._start_new_profile()
        win.name_input.setText("Sita")
        win._on_calculate()
        assert win.kuta_girl_label.text().startswith("Sita: ")
        combo = win.kuta_boy_combo
        names = [combo.itemText(i) for i in range(combo.count())]
        assert names == ["Pick a profile…", "Ravi  (Person)"]
        combo.setCurrentIndex(combo.findData(boy))
        win._on_kuta_match()
        assert win.kuta_table.rowCount() > 0
        assert "Girl: " in win.kuta_score_label.text()
    finally:
        win.close()
        win.deleteLater()
