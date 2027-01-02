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
                         on_token=None, timing=""):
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
        from datetime import date
        assert ns.get_narrative(pid, ns.HOUSE,
                                date.today().year * 100 + 7) is not None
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


def test_house_timing_facts(ref_chart):
    from datetime import date
    t = pr.house_timing_facts(ref_chart, 10, date(2027, 1, 1))
    assert t.startswith("PREDICTION WINDOW: 2027-01-01 to 2028-01-01")
    assert "RUNNING DASAS:" in t and "Mahadasha of " in t
    assert "SLOW TRANSITS OVER THIS HOUSE" in t
    assert "Sarvashtakavarga of this house: " in t
    for line in t.splitlines():  # transit dates stay inside the window
        if line.startswith("- ") and " to " in line and ": 20" in line:
            end = line.rsplit(" to ", 1)[1]
            assert end <= "2028-01-01", line


def test_house_prompt_asks_for_prediction(ref_chart):
    from jhora.ai.prompts import house_prompt
    hf = pr.house_facts(ref_chart, 7)
    plain = house_prompt(ref_chart, hf, max_context=8192)
    assert "**Prediction**" not in plain
    timing = pr.house_timing_facts(ref_chart, 7)
    p = house_prompt(ref_chart, hf, max_context=8192, timing=timing)
    assert "**Prediction**" in p and timing in p
    assert "Use ONLY the TIMING facts" in p


def test_house_repair_skips_the_prediction(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    draft = "Summary text.\n\n**Prediction**\nSaturn transits Aries in June."
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: draft)
    seen = []

    def fake_repair(a, cd, notify=None):
        seen.append(a)
        return a.strip() + " (checked)"
    monkeypatch.setattr(eng, "_repair", fake_repair)
    out = eng.house_narrative(ref_chart, "HOUSE: 7 (x)", timing="t")
    assert seen == ["Summary text.\n\n"]  # only the summary is repaired
    assert out == ("Summary text. (checked)\n\n**Prediction**\n"
                   "Saturn transits Aries in June.")


def test_house_panel_saves_per_year_with_timing(qapp, ref_chart):
    from datetime import date
    from jhora.io import narratives as ns
    from jhora.io import profiles as ps
    from jhora.ui.placement_summary_widget import HouseSummaryPanel
    pid = ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))
    seen = {}

    class E:
        class config:
            provider, model = "claude-cli", ""

        def house_narrative(self, cd, facts, subject, individual,
                            on_token=None, timing=""):
            seen["timing"] = timing
            on_token("x\n\n**Prediction**\ny")
            return "x\n\n**Prediction**\ny"
    panel = HouseSummaryPanel(ai_engine_factory=E,
                              today=lambda: date(2027, 1, 1))
    panel.set_chart(ref_chart, "Ravi", profile_id=pid)
    panel.show_house(4)
    _wait(qapp, panel)
    assert seen["timing"].startswith("PREDICTION WINDOW: 2027-01-01")
    assert ns.get_narrative(pid, ns.HOUSE, 202704).text.endswith(
        "**Prediction**\ny")
    nxt = HouseSummaryPanel(ai_engine_factory=E,
                            today=lambda: date(2028, 3, 1))
    nxt.set_chart(ref_chart, "Ravi", profile_id=pid)
    nxt.show_house(4)  # a new year: a new prediction is written
    _wait(qapp, nxt)
    assert seen["timing"].startswith("PREDICTION WINDOW: 2028-03-01")
