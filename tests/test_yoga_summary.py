"""Birth → Yogas: click a yoga for an AI summary."""

import sys
import time

import pytest

from jhora.calc import yogas as yg


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def _first_with_planets(cd):
    return next(y for y in yg.detect_all(cd) if y.planets)


def test_report_facts(ref_chart):
    y = _first_with_planets(ref_chart)
    facts = yg.report_facts(ref_chart, y)
    assert facts.startswith(f"YOGA: {y.name}")
    assert y.description in facts and y.strength in facts
    assert "Natal Lagna: Sagittarius" in facts
    for g in y.planets:
        assert f"- {g.name.title()}: " in facts
    assert "house " in facts and "nakshatra " in facts


def test_yoga_prompt_and_engine(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import yoga_prompt
    facts = yg.report_facts(ref_chart, _first_with_planets(ref_chart))
    p = yoga_prompt(ref_chart, facts, max_context=8192)
    assert "use ONLY the COMPUTED YOGA facts" in p and facts in p
    assert "Begin immediately" in yoga_prompt(ref_chart, facts,
                                              max_context=1500)
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    seen = {}
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: seen.setdefault("m", m)
                        and "draft")
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: a + " (checked)")
    assert eng.yoga_narrative(ref_chart, facts) == "draft (checked)"
    # With a Prediction, only the summary before it is repaired.
    monkeypatch.setattr(eng, "_chat_completion", lambda m, on_token=None:
                        "Sum.\n\n**Prediction**\nSaturn transits Aries.")
    out = eng.yoga_narrative(ref_chart, facts, timing="T")
    head, _, tail = out.partition("**Prediction**")
    assert "(checked)" in head and "(checked)" not in tail
    assert tail == "\nSaturn transits Aries."
    assert "COMPUTED YOGA" in seen["m"][1]["content"]


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = []

    def yoga_narrative(self, cd, facts, subject, individual, on_token=None,
                       timing=""):
        assert "<<TIMING>>" not in facts and timing.startswith(
            "PREDICTION WINDOW: ")
        name = facts.splitlines()[0][len("YOGA: "):]
        self.calls.append((name, subject, individual))
        on_token(f"About {name}.")
        return f"About {name}."


def _wait(qapp, panel):
    end = time.time() + 10
    while panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def test_panel_writes_caches_and_regenerates(qapp, ref_chart):
    from jhora.ui.yoga_summary_widget import YogaSummaryPanel
    engine = _Engine()
    panel = YogaSummaryPanel(ai_engine_factory=lambda: engine)
    assert "Click a yoga" in panel.text.toPlainText()
    panel.set_chart(ref_chart, "Ravi")
    a, b = yg.detect_all(ref_chart)[:2]
    panel.show_yoga(a)
    _wait(qapp, panel)
    assert f"About {a.name}." in panel.text.toPlainText()
    assert a.name in panel.title.text()
    panel.show_yoga(b)
    _wait(qapp, panel)
    panel.show_yoga(a)  # cached: no new call
    assert [c[0] for c in engine.calls] == [a.name, b.name]
    assert engine.calls[0][1:] == ("Ravi", True)
    assert panel.regen_btn.isEnabled()
    panel.regenerate()
    _wait(qapp, panel)
    assert len(engine.calls) == 3
    panel.set_chart(ref_chart, "Acme", individual=False)
    assert "Click a yoga" in panel.text.toPlainText()


def test_main_window_click_yoga(qapp):
    from jhora.ui.main_window import MainWindow
    engine = _Engine()
    win = MainWindow()
    try:
        win._get_ai_engine = lambda: engine
        win.yoga_summary._ai_engine_factory = lambda: engine
        win.name_input.setText("Tester")
        win._on_calculate()
        assert win.yoga_table.rowCount() == len(win._yogas) > 0
        assert not engine.calls  # nothing written until a click
        win.yoga_table.selectRow(1)
        _wait(qapp, win.yoga_summary)
        name = win._yogas[1].name
        assert engine.calls == [(name, "Tester", True)]
        assert f"About {name}." in win.yoga_summary.text.toPlainText()
    finally:
        win.close()
        win.deleteLater()


def _ravi_profile():
    from jhora.io import profiles as ps
    return ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))


def test_yoga_period_is_stable_and_distinct(ref_chart):
    from jhora.ui.yoga_summary_widget import yoga_period
    ys = yg.detect_all(ref_chart)
    again = yg.detect_all(ref_chart)
    assert [yoga_period(y) for y in ys] == [yoga_period(y) for y in again]
    keys = {(y.name, y.category, y.planets) for y in ys}
    assert len({yoga_period(y) for y in ys}) == len(keys)


def test_summary_saved_with_profile_and_reloaded(qapp, ref_chart):
    from jhora.io import narratives as ns
    from jhora.ui.yoga_summary_widget import YogaSummaryPanel, yoga_period
    pid = _ravi_profile()
    engine = _Engine()
    panel = YogaSummaryPanel(ai_engine_factory=lambda: engine)
    panel.set_chart(ref_chart, "Ravi", profile_id=pid)
    y = yg.detect_all(ref_chart)[0]
    panel.show_yoga(y)
    _wait(qapp, panel)
    from datetime import date
    year = date.today().year
    n = ns.get_narrative(pid, ns.YOGA, yoga_period(y, year))
    assert n.text == f"About {y.name}." and n.model == "claude-cli sonnet"
    assert panel.note.text().startswith("Saved with the profile")

    fresh = YogaSummaryPanel(ai_engine_factory=lambda: engine)
    fresh.set_chart(ref_chart, "Ravi", profile_id=pid)
    fresh.show_yoga(y)
    assert not fresh.busy and len(engine.calls) == 1  # loaded, no AI call
    assert f"About {y.name}." in fresh.text.toPlainText()
    assert fresh.note.text().startswith("Saved with the profile")


def test_unsaved_chart_summary_saved_on_attach(qapp, ref_chart):
    from jhora.io import narratives as ns
    from jhora.ui.yoga_summary_widget import (NOT_SAVED, YogaSummaryPanel,
                                              yoga_period)
    engine = _Engine()
    panel = YogaSummaryPanel(ai_engine_factory=lambda: engine)
    panel.set_chart(ref_chart, "Ravi")
    y = yg.detect_all(ref_chart)[1]
    panel.show_yoga(y)
    _wait(qapp, panel)
    assert panel.note.text() == NOT_SAVED
    pid = _ravi_profile()
    panel.attach_profile(pid)
    from datetime import date
    assert ns.get_narrative(pid, ns.YOGA,
                            yoga_period(y, date.today().year)).text == \
        f"About {y.name}."
    assert panel.note.text().startswith("Saved with the profile")


def test_deleting_profile_drops_yoga_summaries(ref_chart):
    from jhora.io import narratives as ns
    from jhora.io import profiles as ps
    pid = _ravi_profile()
    ns.save_narrative(pid, ns.YOGA, 123, "x")
    ps.delete_profile(pid)
    assert ns.get_narrative(pid, ns.YOGA, 123) is None


def test_timing_facts(ref_chart):
    from datetime import date
    y = _first_with_planets(ref_chart)
    t = yg.timing_facts(ref_chart, y, date(2027, 1, 1))
    assert t.startswith("PREDICTION WINDOW: 2027-01-01 to 2028-01-01")
    assert f"YOGA: {y.name}; forming planets: " in t
    assert "RUNNING DASAS:" in t
    assert ("a forming planet" in t) or ("not a forming planet" in t)
    assert "SLOW TRANSITS OVER NATAL" in t


def test_yoga_prompt_prediction(ref_chart):
    from jhora.ai.prompts import yoga_prompt
    facts = yg.report_facts(ref_chart, _first_with_planets(ref_chart))
    assert "**Prediction**" not in yoga_prompt(ref_chart, facts,
                                               max_context=8192)
    p = yoga_prompt(ref_chart, facts, max_context=8192, timing="T")
    assert "**Prediction**" in p and "--- TIMING" in p


def test_yoga_period_changes_by_year(ref_chart):
    from jhora.ui.yoga_summary_widget import yoga_period
    y = yg.detect_all(ref_chart)[0]
    assert yoga_period(y, 2027) != yoga_period(y, 2028) != yoga_period(y)
