"""Chart Reading page: nine topics from the natal chart, cards, AI."""

import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.calc import chart_reading as cr
from jhora.io import narratives as ns
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi


def test_nine_topics_with_the_expected_significators():
    assert [t.title for t in cr.TOPICS] == [
        "Personality", "True Essence", "External Persona",
        "Karmic Blueprint", "Bravery & Initiative", "Thought & Speech",
        "Harmony & Pleasure", "Optimism & Prosperity",
        "Limitations & Challenges"]
    bodies = {t.key: t.bodies for t in cr.TOPICS}
    assert bodies["personality"] == (None,)
    assert bodies["karmic"] == (Graha.RAHU, Graha.KETU)
    assert bodies["limits"] == (Graha.SATURN,)


def test_reference_chart_facts(ref_chart):
    """1970-04-04 Chennai reference chart (Sagittarius Lagna)."""
    r = {x.topic.key: x for x in cr.all_readings(ref_chart)}
    assert r["personality"].subtitle == "Rising Sign: Sagittarius"
    assert r["essence"].subtitle == "Moon in Pisces"
    assert r["karmic"].subtitle == "Rahu in Aquarius\nKetu in Leo"
    sat = r["limits"].placements[0]
    assert sat.sign is Rasi.ARIES and sat.house == 5
    assert sat.dignity == "debilitated" and sat.rules == (2, 3)
    lord = r["personality"].lagna_lord
    assert lord.name == "Jupiter" and lord.house == 11
    assert lord.retrograde


def test_houses_are_whole_sign_from_lagna(ref_chart):
    lagna = ref_chart.lagna.rasi.value
    for t in cr.TOPICS:
        for p in cr.reading(ref_chart, t.key).placements:
            assert p.house == (p.sign.value - lagna) % 12 + 1
            if p.graha is not None and p.graha.is_node:
                assert p.rules == ()


def test_reading_text_uses_standard_meanings(ref_chart):
    r = cr.reading(ref_chart, "limits")
    text = " ".join(r.paragraphs)
    assert "longevity, discipline" in text        # PLANET_MEANINGS
    assert "initiative, courage" in text          # RASI_MEANINGS (Aries)
    assert "debilitated" in text
    assert "Bharani" in text and "endurance" in text  # nakshatra meaning
    karmic = " ".join(cr.reading(ref_chart, "karmic").paragraphs)
    assert "The axis runs from house" in karmic


@pytest.mark.parametrize("name", ["Asvini", "Purva Shadha", "Uttara Shadha",
                                  "Dhanishta", "Revati"])
def test_every_nakshatra_spelling_has_a_meaning(name):
    assert cr._nak_meaning(name)


def test_collective_charts_avoid_you(ref_chart):
    r = cr.reading(ref_chart, "personality", individual=False)
    assert "you meet" not in r.paragraphs[0]
    assert "this chart meets" in r.paragraphs[0]


def test_report_facts(ref_chart):
    facts = cr.report_facts(ref_chart, cr.reading(ref_chart, "personality"))
    assert facts.startswith("TOPIC: Personality")
    assert "Jupiter (Lagna lord)" in facts and "house 11" in facts


def test_prompt_and_engine_use_repair(ref_chart, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import chart_reading_prompt
    facts = cr.report_facts(ref_chart, cr.reading(ref_chart, "essence"))
    p = chart_reading_prompt(ref_chart, facts, "True Essence",
                             max_context=8192)
    assert '"True Essence"' in p and "use ONLY the COMPUTED TOPIC" in p
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: "draft")
    seen = []
    monkeypatch.setattr(eng, "_repair",
                        lambda a, cd, notify=None: seen.append(a) or "fixed")
    assert eng.chart_reading_narrative(ref_chart, facts, "True Essence") \
        == "fixed"
    assert seen == ["draft"]  # natal claims go through verify-and-repair


# ── GUI ──────────────────────────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


class _Engine:
    class config:
        provider, model = "claude-cli", "sonnet"

    def __init__(self):
        self.calls = []

    def chart_reading_narrative(self, cd, facts, topic, subject, individual,
                                on_token=None):
        self.calls.append((topic, subject))
        on_token(f"**{topic}** prose.")
        return f"**{topic}** prose."


def _wait(qapp, w):
    end = time.time() + 10
    while w.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def test_widget_cards_and_detail(qapp, ref_chart):
    from jhora.ui.chart_reading_widget import ChartReadingWidget
    w = ChartReadingWidget()
    assert w.empty.isVisibleTo(w) or not w.readings
    w.set_person("Ravi", ref_chart)
    assert w.title.text() == "Birth Chart Reading for Ravi"
    assert len(w.cards) == 9
    assert w.cards["essence"].subtitle.text() == "Moon in Pisces"
    assert w.cards["essence"].symbol.text()  # a glyph or abbreviation
    w.cards["limits"].clicked.emit("limits")
    assert w.pages.currentIndex() == 1
    assert "Limitations & Challenges" in w.topic_title.text()
    html = w.detail.toPlainText()
    assert "Saturn" in html and "Debilitated" in html
    w.back_btn.click()
    assert w.pages.currentIndex() == 0 and w.report is None


def test_widget_ai_reading_saved_per_topic(qapp, ref_chart):
    from jhora.io import profiles as ps
    from jhora.ui.chart_reading_widget import ChartReadingWidget
    pid = ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))
    engine = _Engine()
    w = ChartReadingWidget(ai_engine_factory=lambda: engine)
    w.set_person("Ravi", ref_chart, profile_id=pid)
    w.open_topic("essence")
    assert w.ai_btn.text() == "✦ AI Reading"
    w.generate_narrative()
    _wait(qapp, w)
    assert engine.calls == [("True Essence", "Ravi")]
    assert ns.get_narrative(pid, ns.CHART_READING, 2).text == \
        "**True Essence** prose."
    assert w.ai_btn.text() == "✦ Regenerate"
    w.open_topic("persona")  # other topic: nothing yet
    assert "prose." not in w.narrative.toPlainText()
    fresh = ChartReadingWidget(ai_engine_factory=lambda: engine)
    fresh.set_person("Ravi", ref_chart, profile_id=pid)
    fresh.open_topic("essence")
    assert "True Essence prose." in fresh.narrative.toPlainText()


def test_main_window_chart_reading_page(qapp):
    from jhora.io import profiles as ps
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        labels = [win.nav_list.item(i).text()
                  for i in range(win.nav_list.count())]
        assert not any(t.endswith("Chart Reading") for t in labels)
        assert not hasattr(win, "chart_reading_sub")
        # Birth → Reading holds the Birth Chart cards; the rule-based
        # reading sits at the bottom of the Birth tab.
        reading = win.birth_tabs.widget(1)
        assert win.birth_tabs.tabText(1) == "Reading"
        assert reading.isAncestorOf(win.chart_reading)
        assert not reading.isAncestorOf(win.int_output)
        assert win.birth_tabs.widget(0).isAncestorOf(win.int_output)
        assert win.birth_split.widget(1).isAncestorOf(win.int_output)
        idx = 1  # Birth
        win.name_input.setText("Tester")
        win._on_profile_save()
        pid = win._current_profile_id
        win._on_calculate()
        assert win.chart_reading.readings
        assert win.chart_reading._name == "Tester"
        # Picking a profile in the sidebar drives the page.
        win.nav_list.setCurrentRow(idx)
        win.name_input.setText("Other")
        win._on_profile_save()
        win._load_profile(pid)
        assert win.chart_reading._name == "Tester"
        assert win.nav_list.currentRow() == idx  # stays on the page
        assert not hasattr(win.chart_reading, "profile_buttons")
        assert ps.get_profile(pid) is not None  # nothing deleted
    finally:
        win.close()
        win.deleteLater()
