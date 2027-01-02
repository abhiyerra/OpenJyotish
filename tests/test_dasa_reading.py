"""Dasas → Reading: running Mahadasha/Antardasha and an AI reading with
3 things to do and 3 to avoid."""

import sys
import time
from datetime import date

import pytest

from jhora.calc import dasa_reading as dr


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


DAY = date(2027, 1, 1)


def test_current_dasas_nest(ref_chart):
    cur = dr.current_dasas(ref_chart, DAY)
    md, ad, pd = cur.mahadasha, cur.antardasha, cur.pratyantardasha
    assert md.level == "Mahadasha" and ad.level == "Antardasha"
    assert md.start <= ad.start <= DAY < ad.end <= md.end
    assert pd is not None and ad.start <= pd.start <= DAY < pd.end
    assert all(s.start > DAY for s in cur.next_antardashas)
    assert len(cur.next_antardashas) <= 3


def test_report_facts(ref_chart):
    cur = dr.current_dasas(ref_chart, DAY)
    f = dr.report_facts(ref_chart, cur)
    assert f.startswith("DATE: 2027-01-01")
    assert f"Mahadasha of {cur.mahadasha.lord.title()}: " in f
    assert f"Antardasha of {cur.antardasha.lord.title()}: " in f
    assert "in the birth chart: " in f and "left)" in f
    if cur.next_antardashas:
        assert "ANTARDASHAS STILL TO COME" in f


def test_prompt_asks_for_three_dos_and_donts(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import dasa_prompt
    facts = dr.report_facts(ref_chart, dr.current_dasas(ref_chart, DAY))
    p = dasa_prompt(ref_chart, facts, max_context=8192)
    assert "**3 things to do**" in p and "**3 things to avoid**" in p
    assert "use ONLY the COMPUTED DASAS facts" in p and facts in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: "draft")
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: a + " (checked)")
    assert eng.dasa_narrative(ref_chart, facts) == "draft (checked)"


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = 0

    def dasa_narrative(self, cd, facts, subject, individual, on_token=None):
        self.calls += 1
        text = "**3 things to do**\n1. a\n2. b\n3. c"
        on_token(text)
        return text


def _wait(qapp, panel):
    end = time.time() + 10
    while panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def _ravi():
    from jhora.io import profiles as ps
    return ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))


def test_widget_writes_saves_and_reloads(qapp, ref_chart):
    from jhora.io import narratives as ns
    from jhora.ui.dasa_reading_widget import DasaReadingWidget, dasa_key
    pid = _ravi()
    engine = _Engine()
    w = DasaReadingWidget(ai_engine_factory=lambda: engine,
                          today=lambda: DAY)
    assert not w.ai_btn.isEnabled()
    w.set_person("Ravi", ref_chart, profile_id=pid)
    cur = w.current
    html = w.facts.toPlainText()
    assert cur.mahadasha.lord.title() in html and "Next Antardashas" in html
    assert engine.calls == 0  # nothing written until asked
    w.ai_btn.click()
    _wait(qapp, w.panel)
    assert engine.calls == 1
    assert "3 things to do" in w.panel.text.toPlainText()
    saved = ns.get_narrative(pid, ns.DASA, ns.dasa_period(*dasa_key(cur)))
    assert saved is not None and "3 things to do" in saved.text

    again = DasaReadingWidget(ai_engine_factory=lambda: engine,
                              today=lambda: DAY)
    again.set_person("Ravi", ref_chart, profile_id=pid)
    assert "3 things to do" in again.panel.text.toPlainText()
    assert engine.calls == 1 and not again.panel.busy  # loaded, no AI


def test_main_window_has_dasa_reading_tab(qapp):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        tabs = win.dasa_tabs
        assert [tabs.tabText(i) for i in range(tabs.count())] == [
            "Dasa Periods", "Reading"]
        win.name_input.setText("Tester")
        win._on_calculate()
        assert win.dasa_reading.current is not None
        assert "for Tester" in win.dasa_reading.title.text()
    finally:
        win.close()
        win.deleteLater()


GOOD = ("**The period**\nx\n\n**3 things to do**\n1. a\n2. **b** now\n3. c\n\n"
        "**3 things to avoid**\n1. d\n2. e\n3. f\n\nNext: Jupiter.")


def test_structure_check():
    from jhora.ai.engine import has_three_dos_and_donts as ok
    assert ok(GOOD)
    assert not ok(GOOD.replace("3. c\n", ""))               # two dos
    assert not ok(GOOD.replace("**3 things to do**", "**2 things to do**"))
    assert not ok(GOOD.replace("\n3. f", "\n3. f\n4. g"))   # four avoids


def test_repair_that_drops_an_item_is_restored(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    broken = GOOD.replace("**3 things to do**\n1. a\n2. **b** now\n3. c",
                          "**2 things to do**\n1. a\n2. **b** now")
    calls = []

    def chat(messages, on_token=None):
        calls.append(messages)
        return "draft" if len(calls) == 1 else GOOD
    monkeypatch.setattr(eng, "_chat_completion", chat)
    monkeypatch.setattr(eng, "_repair", lambda a, cd, notify=None: broken)
    assert eng.dasa_narrative(ref_chart, "facts") == GOOD
    assert len(calls) == 2 and "exactly three" in calls[1][1]["content"]

    # A restore that is still broken keeps the repaired text.
    calls.clear()
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: calls.append(m) or broken)
    assert eng.dasa_narrative(ref_chart, "facts") == broken
