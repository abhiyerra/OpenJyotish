"""Birth → Planets / Houses: click a row for an AI summary; start page."""

import sys
import time

import pytest

from jhora.calc import placement_reading as pr
from jhora.types.graha import Graha


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_planet_facts(ref_chart):
    f = pr.planet_facts(ref_chart, Graha.SATURN)
    assert f.startswith("BODY: Saturn")
    assert "Natal Lagna: Sagittarius" in f
    assert "Placement: " in f and "rules houses" in f
    assert "nakshatra lord" in f
    assert "Aspects (graha drishti) houses: " in f and "Aspected by: " in f


def test_lagna_and_node_facts(ref_chart):
    lagna = pr.planet_facts(ref_chart, None)
    assert lagna.startswith("BODY: Lagna")
    assert "Rising sign: Sagittarius" in lagna
    assert "Planets aspecting the Lagna: " in lagna
    rahu = pr.planet_facts(ref_chart, Graha.RAHU)
    assert "dignity node" not in rahu and "rules houses" not in rahu


def test_house_facts(ref_chart):
    f = pr.house_facts(ref_chart, 1)
    assert f.startswith("HOUSE: 1 (")
    assert "Sign (whole sign from the Lagna): Sagittarius" in f
    assert "House lord Jupiter: " in f
    assert "Planets aspecting the house: " in f
    seventh = pr.house_facts(ref_chart, 7)
    assert "Sign (whole sign from the Lagna): Gemini" in seventh
    assert "House lord Mercury: " in seventh


def test_prompts_and_engine_repair(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import house_prompt, planet_prompt
    pf = pr.planet_facts(ref_chart, Graha.MOON)
    hf = pr.house_facts(ref_chart, 4)
    assert "use ONLY the COMPUTED PLACEMENT facts" in planet_prompt(
        ref_chart, pf, max_context=8192)
    assert "use ONLY the COMPUTED HOUSE facts" in house_prompt(
        ref_chart, hf, max_context=8192)
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: "draft")
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: a + " (checked)")
    assert eng.planet_narrative(ref_chart, pf) == "draft (checked)"
    assert eng.house_narrative(ref_chart, hf) == "draft (checked)"


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = []

    def planet_narrative(self, cd, facts, subject, individual,
                         on_token=None):
        head = facts.splitlines()[0]
        self.calls.append(head)
        on_token(f"About {head}.")
        return f"About {head}."

    house_narrative = planet_narrative


def _wait(qapp, panel):
    end = time.time() + 10
    while panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def test_main_window_planet_and_house_clicks_are_saved(qapp):
    from jhora.io import narratives as ns
    from jhora.ui.main_window import MainWindow
    engine = _Engine()
    win = MainWindow()
    try:
        for panel in (win.planet_summary, win.house_summary):
            panel._ai_engine_factory = lambda: engine
        win.name_input.setText("Tester")
        win._on_profile_save()
        pid = win._current_profile_id
        win._on_calculate()
        assert "Click a planet" in win.planet_summary.text.toPlainText()
        assert win._planet_bodies[-1] is None  # Lagna row last
        win.planet_table.selectRow(6)  # Saturn
        _wait(qapp, win.planet_summary)
        assert engine.calls == ["BODY: Saturn"]
        assert ns.get_narrative(pid, ns.PLANET, int(Graha.SATURN) + 1) \
            .text == "About BODY: Saturn."
        win.planet_table.selectRow(len(win._planet_bodies) - 1)
        _wait(qapp, win.planet_summary)
        assert engine.calls[-1] == "BODY: Lagna"
        assert ns.get_narrative(pid, ns.PLANET, 100) is not None
        win.house_table.selectRow(6)
        _wait(qapp, win.house_summary)
        assert engine.calls[-1].startswith("HOUSE: 7 (")
        assert ns.get_narrative(pid, ns.HOUSE, 7) is not None
        assert "House 7" in win.house_summary.title.text()
    finally:
        win.close()
        win.deleteLater()


def _save(name, year):
    from jhora.io import profiles as ps
    return ps.save_profile(ps.Profile(
        name=name, year=year, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))


def test_start_page_without_profiles_is_birth(qapp):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        assert win.nav_list.currentRow() == 1
        assert win.chart_data is None
    finally:
        win.close()
        win.deleteLater()


def test_start_page_with_profiles_opens_last_on_dashboard(qapp):
    from jhora.ui.main_window import MainWindow
    first = _save("Asha", 1980)
    second = _save("Ravi", 1970)
    win = MainWindow()
    try:  # nothing remembered yet: the first in the list (Asha)
        assert win.nav_list.currentRow() == 0
        assert win._current_profile_id == first
        assert win.chart_data is not None
        win._load_profile(second)
    finally:
        win.close()
        win.deleteLater()
    again = MainWindow()
    try:  # Ravi was loaded last
        assert again.nav_list.currentRow() == 0
        assert again._current_profile_id == second
        assert again.name_input.text() == "Ravi"
    finally:
        again.close()
        again.deleteLater()
