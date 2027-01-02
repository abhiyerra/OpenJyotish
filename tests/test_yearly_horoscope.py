"""Dashboard → Yearly Horoscope: dasa, slow transits, Sade Sati, Varshaphal."""

import os
import sys
from datetime import date, timedelta

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.calc import yearly_horoscope as yh
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi


@pytest.fixture(scope="module")
def report(ref_chart):
    return yh.yearly_report(ref_chart, 2027)


def test_each_slow_planet_covers_the_whole_year(report):
    for g in yh.SLOW_PLANETS:
        spells = report.spells_for(g)
        assert spells[0].start == date(2027, 1, 1)
        assert spells[-1].end == date(2027, 12, 31)
        assert not spells[0].start_in_year and not spells[-1].end_in_year
        for a, b in zip(spells, spells[1:]):
            assert b.start == a.end + timedelta(days=1)
            assert a.sign != b.sign


def test_known_2027_ingresses(report):
    """Saturn enters sidereal Aries in early June 2027 (retrograding back
    to Pisces in October); mean Rahu spends 2027 in Capricorn."""
    saturn = report.spells_for(Graha.SATURN)
    assert [s.sign for s in saturn] == [Rasi.PISCES, Rasi.ARIES,
                                        Rasi.PISCES]
    assert date(2027, 5, 30) <= saturn[1].start <= date(2027, 6, 6)
    assert saturn[2].retrograde
    rahu = report.spells_for(Graha.RAHU)
    assert [s.sign for s in rahu] == [Rasi.CAPRICORN]


def test_ketu_opposite_rahu(report):
    rahu = report.spells_for(Graha.RAHU)
    ketu = report.spells_for(Graha.KETU)
    assert [(s.start, s.end) for s in rahu] == [(s.start, s.end)
                                                for s in ketu]
    for r, k in zip(rahu, ketu):
        assert k.sign.value == (r.sign.value + 6) % 12


def test_houses_and_favourable_rule(report, ref_chart):
    moon = ref_chart.planets[Graha.MOON].rasi.value
    lagna = ref_chart.lagna.rasi.value
    for s in report.spells:
        assert s.house_from_moon == (s.sign.value - moon) % 12 + 1
        assert s.house_from_lagna == (s.sign.value - lagna) % 12 + 1
        assert s.favourable == (s.house_from_moon
                                in yh.TRANSIT_GOOD[s.planet])
        assert 0 < s.sav <= 56


def test_dasas_overlap_the_year(report):
    assert report.mahadashas and report.antardashas
    y0, y1 = date(2027, 1, 1), date(2027, 12, 31)
    for d in report.dasas:
        assert d.start <= y1 and d.end >= y0
    md = report.mahadashas[0]
    assert all(md.start <= a.start for a in report.antardashas)
    # Antardashas are contiguous.
    ads = report.antardashas
    for a, b in zip(ads, ads[1:]):
        assert a.end == b.start


def test_dasa_lord_houses(ref_chart):
    """House occupied and houses ruled are counted from the Lagna."""
    r = yh.yearly_report(ref_chart, 2027)
    for d in r.dasas:
        if d.lord in ("Rahu", "Ketu"):
            assert d.rules == ()
        else:
            assert len(d.rules) in (1, 2)
        assert d.themes


def test_saturn_phases_are_relative_to_moon(report):
    for p in report.saturn_phases:
        assert p.end >= date(2027, 1, 1) and p.start <= date(2027, 12, 31)
        assert p.kind in ("Sade Sati", "Kantaka Shani", "Ashtama Shani")
    # Consistency with the Saturn spells: a spell 12/1/2 from the Moon is
    # Sade Sati.
    for s in report.spells_for(Graha.SATURN):
        if s.house_from_moon in (12, 1, 2):
            assert any(p.kind == "Sade Sati" for p in report.saturn_phases)


def test_months(report):
    assert [m.month for m in report.months] == list(range(1, 13))
    for m in report.months:
        n = len(m.good)
        assert len(m.good) + len(m.hard) == len(yh.MONTH_PLANETS)
        expected = (yh.MonthRating.GOOD if n >= 3 else
                    yh.MonthRating.MIXED if n else
                    yh.MonthRating.CHALLENGING)
        assert m.rating is expected
        assert m.focus == yh.HOUSE_THEMES[m.sun_house]


def test_varshaphal(report, ref_chart):
    v = report.varshaphal
    age = 2027 - ref_chart.birth_date.year
    assert v.age == age
    assert v.muntha_house == age % 12 + 1  # one sign a year from Lagna
    assert v.pravesh_local.year == 2027
    # The return falls within a couple of days of the birthday.
    bday = date(2027, ref_chart.birth_date.month, ref_chart.birth_date.day)
    assert abs((v.pravesh_local.date() - bday).days) <= 3


@pytest.mark.parametrize("house, grade", [
    (10, "very favourable"), (1, "favourable"), (5, "favourable"),
    (8, "challenging"), (12, "challenging")])
def test_muntha_grade(house, grade):
    from datetime import datetime
    v = yh.Varshaphal(datetime(2027, 1, 1), 30, Rasi.ARIES, house)
    assert v.muntha_grade == grade


def test_no_varshaphal_in_birth_year(ref_chart):
    r = yh.yearly_report(ref_chart, ref_chart.birth_date.year)
    assert r.varshaphal is None


def test_highlights_mention_the_essentials(report):
    text = " ".join(report.highlights)
    assert "Mahadasha" in text and "Jupiter" in text and "Saturn" in text
    assert "Solar return" in text


# ── GUI ──────────────────────────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_widget_empty_then_report(qapp, ref_chart):
    from jhora.ui.yearly_horoscope_widget import YearlyHoroscopeWidget
    w = YearlyHoroscopeWidget(today=lambda: date(2027, 1, 1))
    assert w.year == 2027 and "Calculate a chart" in w.subtitle.text()
    w.set_person("Abhi", ref_chart)
    assert w.title.text() == "2027 Yearly Horoscope for Abhi"
    assert [c.text() for c in w.month_chips][:2] == ["Jan", "Feb"]
    html = w.detail.toHtml()
    for section in ("Highlights", "Dasa periods", "Major transits",
                    "Month by month", "Varshaphal"):
        assert section in html
    w.next_btn.click()
    assert w.year == 2028 and w.report.year == 2028
    assert w.title.text().startswith("2028")
    w.prev_btn.click()
    w.prev_btn.click()
    assert w.report.year == 2026


def test_widget_non_individual_wording(qapp, ref_chart):
    from jhora.ui.yearly_horoscope_widget import YearlyHoroscopeWidget
    w = YearlyHoroscopeWidget(today=lambda: date(2027, 1, 1))
    w.set_person("Acme", ref_chart, individual=False)
    assert "year of age" not in w.detail.toPlainText()
    assert "for Acme" in w.title.text()


def test_main_window_yearly_tab(qapp):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        win.name_input.setText("Tester")
        win._on_calculate()
        labels = [win.nav_list.item(i).text()
                  for i in range(win.nav_list.count())]
        idx = next(i for i, t in enumerate(labels) if t.endswith("Dashboard"))
        reports = win.page_stack.widget(idx)
        assert [reports.tabText(i) for i in range(reports.count())] == [
            "Daily Horoscope", "Monthly Horoscope", "Yearly Horoscope",
            "TL;DR"]
        assert reports.widget(2) is win.yearly_horoscope
        assert win.yearly_horoscope.report is not None
        assert "for Tester" in win.yearly_horoscope.title.text()
    finally:
        win.close()
        win.deleteLater()


# ── AI narrative ─────────────────────────────────────────────────────────

def test_report_facts_cover_every_section(report):
    facts = yh.report_facts(report)
    assert "YEAR: 2027" in facts
    for part in ("DASA PERIODS", "SLOW TRANSITS", "MONTHS", "VARSHAPHAL"):
        assert part in facts
    assert "Saturn transits Aries 2027-06-0" in facts
    assert facts.count("\n- ") >= len(report.dasas) + len(report.spells) + 12


def test_yearly_prompt_keeps_task_and_facts(ref_chart, report):
    from jhora.ai.prompts import yearly_prompt
    facts = yh.report_facts(report)
    p = yearly_prompt(ref_chart, facts, max_context=8192)
    assert "use ONLY the COMPUTED YEAR facts" in p
    assert facts in p and "address them as" in p
    corp = yearly_prompt(ref_chart, facts, "Acme", individual=False,
                         max_context=8192)
    assert "Acme" in corp and "third person" in corp
    # A tiny budget truncates the chart/facts, never the task.
    small = yearly_prompt(ref_chart, facts, max_context=1500)
    assert "Begin the horoscope immediately" in small


def test_engine_yearly_narrative_uses_facts_without_repair(ref_chart,
                                                           report,
                                                           monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    seen = {}

    def fake_completion(messages, on_token=None):
        seen.setdefault("messages", messages)  # the horoscope call
        on_token and on_token("**Overview**")
        return "**Overview** A good year."
    monkeypatch.setattr(eng, "_chat_completion", fake_completion)
    monkeypatch.setattr(eng, "_repair", lambda *a, **k: pytest.fail(
        "yearly narrative must not run the today-based repair pass"))
    tokens = []
    out = eng.yearly_narrative(ref_chart, yh.report_facts(report),
                               on_token=tokens.append)
    assert out == "**Overview** A good year." and tokens == ["**Overview**"]
    assert seen["messages"][0]["role"] == "system"
    assert "COMPUTED YEAR" in seen["messages"][1]["content"]


class _FakeEngine:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []

    def yearly_narrative(self, cd, facts, subject, individual,
                         on_token=None):
        self.calls.append((facts, subject, individual))
        if self.fail:
            raise RuntimeError("server offline")
        on_token("**Overview** ")
        on_token(f"{subject}'s year.")
        return f"**Overview** {subject}'s year."


def _wait(qapp, w):
    import time
    end = time.time() + 10
    while w.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()
    assert not w.busy


def test_widget_ai_narrative_streams_and_caches(qapp, ref_chart):
    from jhora.ui.yearly_horoscope_widget import YearlyHoroscopeWidget
    engine = _FakeEngine()
    w = YearlyHoroscopeWidget(today=lambda: date(2027, 1, 1),
                              ai_engine_factory=lambda: engine)
    assert not w.ai_btn.isEnabled()  # no chart yet
    w.set_person("Abhi", ref_chart)
    assert w.ai_btn.isEnabled() and w.ai_btn.text() == "✦ AI Narrative"
    assert "AI Narrative" in w.narrative.toPlainText()  # the hint

    w.ai_btn.click()
    assert w.views.currentWidget() is w.narrative
    _wait(qapp, w)
    assert "Abhi's year." in w.narrative.toPlainText()
    facts, subject, individual = engine.calls[0]
    assert "YEAR: 2027" in facts and subject == "Abhi" and individual
    assert w.ai_btn.text() == "✦ Regenerate"

    w.next_btn.click()  # 2028: nothing written yet
    assert "Abhi's year." not in w.narrative.toPlainText()
    assert w.ai_btn.text() == "✦ AI Narrative"
    w.prev_btn.click()  # back to 2027: cached, no new call
    assert "Abhi's year." in w.narrative.toPlainText()
    assert len(engine.calls) == 1


def test_widget_ai_narrative_error(qapp, ref_chart):
    from jhora.ui.yearly_horoscope_widget import YearlyHoroscopeWidget
    w = YearlyHoroscopeWidget(today=lambda: date(2027, 1, 1),
                              ai_engine_factory=lambda: _FakeEngine(True))
    w.set_person("Abhi", ref_chart)
    w.generate_narrative()
    _wait(qapp, w)
    assert "server offline" in w.narrative.toPlainText()
    assert w.ai_btn.isEnabled() and w.ai_btn.text() == "✦ AI Narrative"


def test_widget_ai_narrative_collective_chart(qapp, ref_chart):
    from jhora.ui.yearly_horoscope_widget import YearlyHoroscopeWidget
    engine = _FakeEngine()
    w = YearlyHoroscopeWidget(today=lambda: date(2027, 1, 1),
                              ai_engine_factory=lambda: engine)
    w.set_person("Acme", ref_chart, individual=False)
    w.generate_narrative()
    _wait(qapp, w)
    assert engine.calls[0][1:] == ("Acme", False)


def test_yearly_prompt_asks_for_focus_and_avoid(ref_chart, report):
    from jhora.ai.prompts import yearly_prompt, monthly_prompt, daily_prompt
    facts = yh.report_facts(report)
    for fn in (yearly_prompt, monthly_prompt, daily_prompt):
        p = fn(ref_chart, facts, max_context=8192)
        assert "**3 things to focus on**" in p
        assert "**3 things to avoid**" in p


def test_horoscope_lists_restored_to_three(ref_chart, report, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    broken = ("**Overview** x\n\n**3 things to focus on**\n1. a\n2. b\n\n"
              "**3 things to avoid**\n1. c\n2. d\n3. e")
    fixed = broken.replace("2. b\n", "2. b\n3. f\n")
    replies = iter([broken, fixed])
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: next(replies))
    assert eng.yearly_narrative(ref_chart, yh.report_facts(report)) == fixed


def test_instruction_section_is_never_truncated():
    from jhora.ai.prompts import _truncate_sections
    task = "T" * 3000 + " Begin immediately."
    out = _truncate_sections({"task": task, "facts": "F" * 3000},
                             100, order=["task", "facts"])
    assert out.startswith(task) and "F" * 50 not in out
