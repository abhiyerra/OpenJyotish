"""Birth → Interpretation: eleven computed topics with AI readings."""

import sys
import time

import pytest

from jhora.calc import interpretation as it
from jhora.types.graha import Graha

TITLES = [
    "Life Goals Analysis", "Your Dominant Energy", "Career Insights",
    "Wealth Insights", "Planetary Insights", "Aspects Insights",
    "Relationship Insights", "Your Favorable and Unfavorable Colors",
    "How the World Sees You", "Hidden Mind Patterns",
    "Sacred Sounds Based on Your Birth Chart"]


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_eleven_topics_in_order():
    assert [t.title for t in it.TOPICS] == TITLES
    assert all(t.guidance and t.intro for t in it.TOPICS)


def test_every_topic_builds_facts(ref_chart):
    rs = it.all_interpretations(ref_chart)
    assert [r.topic.title for r in rs] == TITLES
    for r in rs:
        assert r.subtitle and r.facts, r.topic.key
        f = it.report_facts(ref_chart, r)
        assert f.startswith(f"TOPIC: {r.topic.title}")
        assert "Natal Lagna: Sagittarius" in f
    # Non-person subjects read cleanly.
    r = it.interpret(ref_chart, "dominant_energy", individual=False)
    assert "the chart's subject" in r.intro and "subjectr" not in r.intro


def test_life_goals_cover_all_houses(ref_chart):
    facts = it.interpret(ref_chart, "life_goals").facts
    for aim in ("Dharma", "Artha", "Kama", "Moksha"):
        assert any(line.startswith(aim) for line in facts)
    ranked = facts[-1]
    counts = [int(x.split()[-1]) for x in
              ranked[len("Ranked by planets: "):].split(", ")]
    assert sum(counts) == 9  # every planet in exactly one aim


def test_colors_follow_functional_benefics(ref_chart):
    from jhora.calc.remedies import _BENEFICS
    facts = "\n".join(it.interpret(ref_chart, "colors").facts)
    fav, spare = facts.split("USE SPARINGLY")
    for g in _BENEFICS[ref_chart.lagna.rasi.value]:
        assert f"({g.name.title()}" in fav
    assert it.PLANET_COLORS[Graha.JUPITER] in fav  # Sagittarius lagna lord


def test_sacred_sounds_quote_table_mantras(ref_chart):
    from jhora.calc.remedies import MANTRA
    facts = "\n".join(it.interpret(ref_chart, "sacred_sounds").facts)
    assert "Naming syllable" in facts and "Ishta Devata" in facts
    assert MANTRA[Graha.JUPITER][0] in facts  # the Lagna lord's beeja


def test_shadbala_picks_ignore_nodes(ref_chart):
    facts = "\n".join(it.interpret(ref_chart, "planetary").facts)
    last = facts.splitlines()[-1]
    assert "Rahu" not in last and "Ketu" not in last


def test_prompt_and_engine(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import interpretation_prompt
    r = it.interpret(ref_chart, "career")
    facts = it.report_facts(ref_chart, r)
    p = interpretation_prompt(ref_chart, facts, r.topic.title,
                              r.topic.guidance, max_context=8192)
    assert '"Career Insights"' in p and r.topic.guidance in p
    assert "use ONLY the COMPUTED TOPIC facts" in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: "draft")
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: a + " (checked)")
    assert eng.interpretation_narrative(ref_chart, facts, "Career Insights",
                                        r.topic.guidance) == "draft (checked)"


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = []

    def interpretation_narrative(self, cd, facts, topic, guidance, subject,
                                 individual, on_token=None):
        self.calls.append(topic)
        on_token(f"About {topic}.")
        return f"About {topic}."


def test_widget_topic_ai_and_save(qapp, ref_chart):
    from jhora.io import narratives as ns
    from jhora.io import profiles as ps
    from jhora.ui.interpretation_widget import InterpretationWidget
    pid = ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))
    engine = _Engine()
    w = InterpretationWidget(ai_engine_factory=lambda: engine)
    w.set_person("Ravi", ref_chart, profile_id=pid)
    assert set(w.cards) == {t.key for t in it.TOPICS}
    assert w.title.text() == "Interpretation for Ravi"
    w.open_topic("wealth")
    assert "The facts" in w.detail.toHtml()
    w.ai_btn.click()
    end = time.time() + 10
    while w.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert engine.calls == ["Wealth Insights"]
    period = [t.key for t in it.TOPICS].index("wealth") + 1
    assert ns.get_narrative(pid, ns.INTERPRETATION, period).text == \
        "About Wealth Insights."
