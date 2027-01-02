"""Dashboard → TL;DR: three things to focus on and three to avoid in the
next 30 days."""

import sys
import time
from datetime import date

import pytest

from jhora.calc import tldr

DAY = date(2027, 1, 1)


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_report_facts(ref_chart):
    f = tldr.report_facts(ref_chart, DAY)
    assert f.startswith("WINDOW: 2027-01-01 to 2027-01-31 (30 days)")
    assert "RUNNING DASAS:" in f and "Mahadasha of " in f
    assert "TRANSITS (house from the natal Moon" in f
    assert "Sade Sati: " in f
    assert "Best days: " in f and "Hardest days: " in f
    assert "_" not in f.split("Best days: ")[1]  # "Parama Mitra", not _
    for line in f.splitlines():  # change dates stay inside the window
        if line.startswith("- 2027") or line.startswith("- 2026"):
            assert "2027-01-01" <= line[2:12] <= "2027-01-31", line


def test_prompt_and_engine(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import tldr_prompt
    facts = tldr.report_facts(ref_chart, DAY)
    p = tldr_prompt(ref_chart, facts, max_context=8192)
    assert "**3 things to focus on**" in p and "**3 things to avoid**" in p
    assert "use ONLY the NEXT 30 DAYS facts" in p and facts in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    good = ("Tone.\n\n**3 things to focus on**\n1. a\n2. b\n3. c\n\n"
            "**3 things to avoid**\n1. d\n2. e\n3. f")
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: good)

    def no_repair(*a, **k):
        raise AssertionError("TL;DR must not be natal-repaired")
    monkeypatch.setattr(eng, "_repair", no_repair)
    assert eng.tldr_narrative(ref_chart, facts) == good


def test_broken_lists_are_restored(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    broken = ("**3 things to focus on**\n1. a\n2. b\n\n"
              "**3 things to avoid**\n1. d\n2. e\n3. f")
    fixed = broken.replace("2. b\n", "2. b\n3. c\n")
    replies = iter([broken, fixed])
    calls = []
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: calls.append(m)
                        or next(replies))
    assert eng.tldr_narrative(ref_chart, "facts") == fixed
    assert "3 things to focus on" in calls[1][1]["content"]


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = 0

    def tldr_narrative(self, cd, facts, subject, individual, on_token=None):
        self.calls += 1
        on_token("**3 things to focus on**\n1. a")
        return "**3 things to focus on**\n1. a"


def test_widget_writes_saves_and_reloads_same_day(qapp, ref_chart):
    from jhora.io import narratives as ns
    from jhora.io import profiles as ps
    from jhora.ui.tldr_widget import TldrWidget
    pid = ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))
    engine = _Engine()
    w = TldrWidget(ai_engine_factory=lambda: engine, today=lambda: DAY)
    assert not w.ai_btn.isEnabled()
    w.set_person("Ravi", ref_chart, profile_id=pid)
    assert "Next 30 days for Ravi" == w.title.text()
    assert "RUNNING DASAS" in w.facts.toPlainText()
    assert engine.calls == 0
    w.ai_btn.click()
    end = time.time() + 10
    while w.panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert engine.calls == 1
    assert ns.get_narrative(pid, ns.TLDR, 20270101) is not None
    again = TldrWidget(ai_engine_factory=lambda: engine, today=lambda: DAY)
    again.set_person("Ravi", ref_chart, profile_id=pid)
    assert "3 things to focus on" in again.panel.text.toPlainText()
    assert engine.calls == 1
    later = TldrWidget(ai_engine_factory=lambda: engine,
                       today=lambda: date(2027, 1, 2))
    later.set_person("Ravi", ref_chart, profile_id=pid)
    assert "Click ✦ TL;DR" in later.panel.text.toPlainText()  # new day
