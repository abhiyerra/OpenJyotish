"""Birth → Nakshatras: the Janma nakshatra and an AI report (Current
Nakshatra, Your Strengths, Your Weaknesses, Your Shakti)."""

import sys
import time

import pytest

from jhora.calc import nakshatra_reading as nr
from jhora.types.nakshatra import Nakshatra as N


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_tables_cover_all_27():
    assert set(nr.LORE) == set(N) and set(nr.NATURE) == set(N)
    assert nr.LORE[N.SHATABHISHA].shakti == "Bheshaja Shakti"
    assert nr.LORE[N.ROHINI].shakti == "Rohana Shakti"
    assert nr.NATURE[N.ROHINI].startswith("Dhruva")
    assert nr.NATURE[N.ASVINI].startswith("Kshipra")


def test_facts_are_for_the_moons_nakshatra(ref_chart):
    nak = ref_chart.moon.nakshatra
    f = nr.report_facts(ref_chart)
    assert f.startswith("JANMA NAKSHATRA (the Moon's at birth): ")
    assert nr.nakshatra_name(ref_chart) in f.splitlines()[0]
    assert nr.LORE[nak].shakti in f and nr.LORE[nak].deity in f
    assert "Gana: " in f and "Nakshatra lord " in f
    s = nr.summary(ref_chart)
    assert s["Shakti"].startswith(nr.LORE[nak].shakti)


def test_prompt_headings_and_engine(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import nakshatra_prompt
    facts = nr.report_facts(ref_chart)
    p = nakshatra_prompt(ref_chart, facts, max_context=8192)
    for h in ("**Current Nakshatra**", "**Your Strengths**",
              "**Your Weaknesses**", "**Your Shakti**"):
        assert h in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: "draft")
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: a + " (checked)")
    assert eng.nakshatra_narrative(ref_chart, facts) == "draft (checked)"


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = 0

    def nakshatra_narrative(self, cd, facts, subject, individual,
                            on_token=None):
        self.calls += 1
        on_token("**Your Shakti**\nx")
        return "**Your Shakti**\nx"


def test_widget_report_saved_and_reloaded(qapp, ref_chart):
    from jhora.io import narratives as ns
    from jhora.io import profiles as ps
    from jhora.ui.nakshatra_widget import NakshatraWidget
    pid = ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))
    engine = _Engine()
    w = NakshatraWidget(ai_engine_factory=lambda: engine)
    assert not w.ai_btn.isEnabled()
    w.set_person("Ravi", ref_chart, profile_id=pid)
    assert nr.nakshatra_name(ref_chart) in w.facts.toPlainText()
    assert engine.calls == 0
    w.ai_btn.click()
    end = time.time() + 10
    while w.panel.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert engine.calls == 1
    assert ns.get_narrative(pid, ns.NAKSHATRA, 1).text == "**Your Shakti**\nx"
    again = NakshatraWidget(ai_engine_factory=lambda: engine)
    again.set_person("Ravi", ref_chart, profile_id=pid)
    assert "Your Shakti" in again.panel.text.toPlainText()
    assert engine.calls == 1 and not again.panel.busy
