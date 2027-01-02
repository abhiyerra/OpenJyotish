"""Birth → Varga: click a planet (or the Lagna) for an AI summary."""

import sys
import time

import pytest

from jhora.calc import varga_reading as vr
from jhora.charts.varga import VargaChartComputer
from jhora.types.graha import Graha
from jhora.types.varga import VargaLevel


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def _d9(cd):
    return VargaChartComputer().compute(cd, VargaLevel.D_9)


def test_report_facts_planet(ref_chart):
    vcd = _d9(ref_chart)
    facts = vr.report_facts(ref_chart, vcd, Graha.VENUS)
    vp = vcd.positions[Graha.VENUS]
    assert facts.startswith("VARGA: D-9 Navamsa")
    assert "marriage and the spouse" in facts
    assert "BODY: Venus" in facts
    assert "Natal (D-1) Lagna: Sagittarius" in facts
    assert f"In the D-9: {vp.rasi.full_name}" in facts
    assert "house " in facts and "Vargottama" in facts
    assert "Sign lord " in facts


def test_report_facts_lagna_and_node(ref_chart):
    vcd = _d9(ref_chart)
    lagna = vr.report_facts(ref_chart, vcd, None)
    assert "BODY: Lagna" in lagna
    assert "Planets in the Lagna sign in the D-9" in lagna
    rahu = vr.report_facts(ref_chart, vcd, Graha.RAHU)
    assert "dignity node" not in rahu


def test_every_level_has_a_theme():
    assert set(vr.VARGA_THEMES) == set(VargaLevel)


def test_varga_prompt_and_engine_skips_repair(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import varga_prompt
    facts = vr.report_facts(ref_chart, _d9(ref_chart), Graha.MOON)
    p = varga_prompt(ref_chart, facts, max_context=8192)
    assert "use ONLY the COMPUTED VARGA PLACEMENT facts" in p and facts in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    seen = {}
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: seen.setdefault("m", m)
                        and "draft")

    def _no_repair(*a, **k):
        raise AssertionError("varga summaries must not be natal-repaired")
    monkeypatch.setattr(eng, "_repair", _no_repair)
    assert eng.varga_narrative(ref_chart, facts) == "draft"
    assert "COMPUTED VARGA PLACEMENT" in seen["m"][1]["content"]


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = []

    def varga_narrative(self, cd, facts, subject, individual, on_token=None,
                        timing=""):
        self.timing, self.facts = timing, facts
        body = next(l for l in facts.splitlines()
                    if l.startswith("BODY: "))[len("BODY: "):]
        self.calls.append((body, subject, individual))
        on_token(f"About {body}.")
        return f"About {body}."


def _wait(qapp, panel):
    end = time.time() + 10
    while panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def test_period_is_stable_and_distinct(ref_chart):
    from jhora.ui.varga_summary_widget import VargaItem, varga_period
    vcd = _d9(ref_chart)
    d10 = VargaChartComputer().compute(ref_chart, VargaLevel.D_10)
    keys = [varga_period(VargaItem(v, b))
            for v in (vcd, d10) for b in [*vcd.positions, None]]
    assert len(set(keys)) == len(keys)
    assert varga_period(VargaItem(vcd, Graha.SUN)) == \
        varga_period(VargaItem(_d9(ref_chart), Graha.SUN))


def test_main_window_click_row_and_save(qapp):
    from jhora.io import narratives as ns
    from jhora.ui.main_window import MainWindow
    from jhora.ui.varga_summary_widget import VargaItem, varga_period
    engine = _Engine()
    win = MainWindow()
    try:
        win.varga_summary._ai_engine_factory = lambda: engine
        tabs = win.birth_tabs
        assert "Varga" in [tabs.tabText(i) for i in range(tabs.count())]
        assert "Click a row" in win.varga_summary.text.toPlainText()
        win.name_input.setText("Tester")
        win._on_profile_save()
        pid = win._current_profile_id
        win._on_calculate()
        n = win.varga_table.rowCount()
        assert n == len(win._varga_bodies) and win._varga_bodies[-1] is None
        assert not engine.calls  # nothing written until a click
        win.varga_table.selectRow(0)
        _wait(qapp, win.varga_summary)
        first = win._varga_bodies[0]
        assert engine.calls == [(first.name.title(), "Tester", True)]
        assert f"About {first.name.title()}." in \
            win.varga_summary.text.toPlainText()
        from datetime import date
        saved = ns.get_narrative(pid, ns.VARGA, varga_period(
            VargaItem(win._varga_vcd, first), date.today().year))
        assert engine.timing.startswith("PREDICTION WINDOW: ")
        assert "<<TIMING>>" not in engine.facts
        assert "PREDICTION WINDOW" not in engine.facts  # kept apart
        assert saved.text == f"About {first.name.title()}."
        assert win.varga_summary.note.text().startswith(
            "Saved with the profile")
        win.varga_table.selectRow(n - 1)  # the Lagna
        _wait(qapp, win.varga_summary)
        assert engine.calls[-1][0] == "Lagna"
    finally:
        win.close()
        win.deleteLater()


def test_timing_facts(ref_chart):
    from datetime import date
    d10 = VargaChartComputer().compute(ref_chart, VargaLevel.D_10)
    t = vr.timing_facts(ref_chart, d10, Graha.SATURN, date(2027, 1, 1))
    assert t.startswith("PREDICTION WINDOW: 2027-01-01 to 2028-01-01")
    assert "VARGA: D-10 Dasamsa (career" in t
    assert "RUNNING DASAS, their lords in the D-10:" in t
    assert "from the D-10 Lagna" in t
    assert "D-1 SLOW TRANSITS OVER NATAL SATURN" in t
    lagna = vr.timing_facts(ref_chart, d10, None, date(2027, 1, 1))
    assert "D-1 SLOW TRANSITS OVER THE 1st HOUSE:" in lagna
    assert "from the Lagna" not in lagna  # no duplicate reference


def test_varga_prompt_prediction_and_yearly_period(ref_chart):
    from jhora.ai.prompts import varga_prompt
    from jhora.io import narratives as ns
    facts = vr.report_facts(ref_chart, _d9(ref_chart), Graha.MOON)
    assert "**Prediction**" not in varga_prompt(ref_chart, facts,
                                                max_context=8192)
    p = varga_prompt(ref_chart, facts, max_context=8192, timing="T")
    assert "**Prediction**" in p and "--- TIMING" in p
    assert ns.varga_period(9, "DEFAULT", "Moon") != \
        ns.varga_period(9, "DEFAULT", "Moon", year=2027)
    assert ns.varga_period(9, "DEFAULT", "Moon", year=2027) != \
        ns.varga_period(9, "DEFAULT", "Moon", year=2028)
