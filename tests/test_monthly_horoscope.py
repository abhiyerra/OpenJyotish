"""Dashboard → Monthly Horoscope: dasa to PD, ingresses, stations, days."""

import os
import sys
import time
from datetime import date

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.calc import daily_planner as dp
from jhora.calc import monthly_horoscope as mh
from jhora.calc import yearly_horoscope as yh
from jhora.io import narratives as ns
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi


@pytest.fixture(scope="module")
def jan(ref_chart):
    return mh.monthly_report(ref_chart, 2027, 1)


@pytest.fixture(scope="module")
def jun(ref_chart):
    return mh.monthly_report(ref_chart, 2027, 6)


def test_days_cover_the_month(jan, ref_chart):
    assert [d.day for d in jan.days] == [date(2027, 1, n)
                                         for n in range(1, 32)]
    # Same rating the Daily Horoscope gives at the birth place.
    from jhora.charts.chart import ChartBuilder
    east = -ChartBuilder._parse_tz(ref_chart.timezone)
    moon = ref_chart.planets[Graha.MOON].longitude
    d = dp.rate_day(date(2027, 1, 10), moon, ref_chart.latitude,
                    ref_chart.longitude, east)
    assert jan.days[9] == d
    assert (jan.count(dp.DayRating.GREEN) + jan.count(dp.DayRating.AMBER)
            + jan.count(dp.DayRating.RED)) == 31
    assert jan.best_days == [d.day for d in jan.days
                             if d.rating is dp.DayRating.GREEN]


def test_known_january_2027_events(jan):
    """Mars stations retrograde ~10-11 Jan 2027; New Moon 7-8 Jan, Full
    Moon 22 Jan (IST); Jupiter retrogrades back into Cancer late Jan."""
    mars = [s for s in jan.stations if s.planet is Graha.MARS]
    assert mars and mars[0].direction == "retrograde"
    assert date(2027, 1, 9) <= mars[0].day <= date(2027, 1, 12)
    kinds = {(x.kind, x.day) for x in jan.lunations}
    assert ("Full Moon", date(2027, 1, 22)) in kinds
    assert any(k == "New Moon" and date(2027, 1, 7) <= d <= date(2027, 1, 8)
               for k, d in kinds)
    jup = [p for p in jan.ingresses if p.planet is Graha.JUPITER]
    assert [p.sign for p in jup] == [Rasi.CANCER]


def test_saturn_enters_aries_in_june(jun):
    sat = [p for p in jun.ingresses if p.planet is Graha.SATURN]
    assert [p.sign for p in sat] == [Rasi.ARIES]
    assert date(2027, 5, 30) <= sat[0].day <= date(2027, 6, 6)
    merc = [s for s in jun.stations if s.planet is Graha.MERCURY]
    assert merc and merc[0].direction == "retrograde"


def test_placements_at_month_start(jan, ref_chart):
    assert [p.planet for p in jan.placements] == list(mh.PLANETS)
    moon = ref_chart.planets[Graha.MOON].rasi.value
    for p in jan.placements + jan.ingresses:
        assert p.house_from_moon == (p.sign.value - moon) % 12 + 1
        assert p.favourable == (p.house_from_moon
                                in yh.TRANSIT_GOOD[p.planet])
    rahu = next(p for p in jan.placements if p.planet is Graha.RAHU)
    ketu = next(p for p in jan.placements if p.planet is Graha.KETU)
    assert ketu.sign.value == (rahu.sign.value + 6) % 12


def test_ingresses_sorted_and_in_month(jan):
    days = [p.day for p in jan.ingresses]
    assert days == sorted(days)
    assert all(d.month == 1 and d.year == 2027 for d in days)


def test_dasa_down_to_pratyantardasha(jan):
    levels = [d.level for d in jan.dasas]
    assert levels[0] == "Mahadasha" and "Antardasha" in levels
    pds = [d for d in jan.dasas if d.level == "Pratyantardasha"]
    assert pds
    for d in jan.dasas:
        assert d.start <= date(2027, 1, 31) and d.end >= date(2027, 1, 1)
    for a, b in zip(pds, pds[1:]):
        assert a.end == b.start


def test_outlook_matches_yearly_report(jan, ref_chart):
    year = yh.yearly_report(ref_chart, 2027)
    assert jan.outlook == year.months[0]


def test_december_rolls_over(ref_chart):
    dec = mh.monthly_report(ref_chart, 2027, 12)
    assert dec.days[-1].day == date(2027, 12, 31)
    assert any(d.level == "Pratyantardasha" for d in dec.dasas)


def test_other_location_changes_day_times(ref_chart):
    here = mh.monthly_report(ref_chart, 2027, 1)
    far = mh.monthly_report(ref_chart, 2027, 1, 45.52, -122.68,
                            "America/Los_Angeles", "Portland")
    assert far.place == "Portland" and len(far.days) == 31
    # Lunations fall on the local date: Full Moon 22 Jan 12:17 UTC is
    # still 22 Jan in Portland, New Moon 7 Jan 20:24 UTC is 7 Jan there
    # but 8 Jan in India.
    assert {x.day for x in here.lunations if x.kind == "New Moon"} == \
        {date(2027, 1, 8)}
    assert {x.day for x in far.lunations if x.kind == "New Moon"} == \
        {date(2027, 1, 7)}


def test_highlights_and_facts(jan):
    text = " ".join(jan.highlights)
    assert "month overall" in text and "Dasa:" in text
    assert "Full Moon on 22 Jan" in text
    facts = mh.report_facts(jan)
    for part in ("MONTH: January 2027", "DASA PERIODS", "PLANETS AS THE "
                 "MONTH OPENS", "CHANGES DURING THE MONTH", "LUNATIONS",
                 "DAY RATINGS"):
        assert part in facts


def test_monthly_prompt_and_engine(ref_chart, jan, monkeypatch):
    from jhora.ai.engine import AiConfig, AiEngine
    from jhora.ai.prompts import monthly_prompt
    facts = mh.report_facts(jan)
    p = monthly_prompt(ref_chart, facts, max_context=8192)
    assert "use ONLY the COMPUTED MONTH facts" in p and facts in p
    assert "Begin the horoscope immediately" in monthly_prompt(
        ref_chart, facts, max_context=1500)
    eng = AiEngine(AiConfig(max_context_tokens=8192))
    seen = {}
    monkeypatch.setattr(eng, "_chat_completion",
                        lambda m, on_token=None: seen.setdefault("m", m)
                        and "ok")
    monkeypatch.setattr(eng, "_repair", lambda *a, **k: pytest.fail("no"))
    assert eng.monthly_narrative(ref_chart, facts) == "ok"
    assert "COMPUTED MONTH" in seen["m"][1]["content"]


def test_month_period_key():
    assert ns.month_period(2027, 3) == 202703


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

    def monthly_narrative(self, cd, facts, subject, individual,
                          on_token=None):
        self.calls.append(facts)
        on_token("**Overview** month.")
        return "**Overview** month."


def _wait(qapp, w):
    end = time.time() + 10
    while w.busy and time.time() < end:
        qapp.processEvents()
        time.sleep(0.01)
    qapp.processEvents()


def _widget(**kw):
    from jhora.ui.monthly_horoscope_widget import MonthlyHoroscopeWidget
    return MonthlyHoroscopeWidget(today=lambda: date(2027, 1, 15), **kw)


def test_widget_calendar_and_navigation(qapp, ref_chart):
    w = _widget()
    assert (w.year, w.month) == (2027, 1)
    assert "Calculate a chart" in w.subtitle.text()
    w.set_person("Abhi", ref_chart)
    assert w.title.text() == "January 2027 Monthly Horoscope for Abhi"
    # 1 Jan 2027 is a Friday: five blank cells first (Sunday-first grid).
    texts = [c.text() for c in w.day_cells]
    assert texts[:6] == ["", "", "", "", "", "1"]
    assert texts[5 + 30] == "31" and texts[36] == ""
    assert "Dates this month" in w.detail.toHtml()
    w.prev_btn.click()
    assert (w.year, w.month) == (2026, 12)
    w.next_btn.click()
    w.next_btn.click()
    assert (w.year, w.month) == (2027, 2)
    assert w.report.month == 2
    assert [c.text() for c in w.day_cells][:2] == ["", "1"]  # Feb 1 = Mon


def test_widget_uses_location_fn(qapp, ref_chart):
    from jhora.ui.daily_planner_widget import PlannerLocation
    loc = PlannerLocation(45.52, -122.68, "America/Los_Angeles", "Portland")
    w = _widget(location_fn=lambda: loc)
    w.set_person("Abhi", ref_chart)
    assert w.report.place == "Portland"
    assert "Portland" in w.detail.toPlainText()


def test_widget_monthly_narrative_saved_per_month(qapp, ref_chart):
    from jhora.io import profiles as ps
    pid = ps.save_profile(ps.Profile(
        name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
        tz="+0530", latitude=13.08, longitude=80.27))
    engine = _Engine()
    w = _widget(ai_engine_factory=lambda: engine)
    w.set_person("Ravi", ref_chart, profile_id=pid)
    w.generate_narrative()
    _wait(qapp, w)
    assert "MONTH: January 2027" in engine.calls[0]
    n = ns.get_narrative(pid, ns.MONTHLY, 202701)
    assert n.text == "**Overview** month."
    assert ns.get_narrative(pid, ns.YEARLY, 2027) is None  # separate kind
    w.next_btn.click()
    assert "month." not in w.narrative.toPlainText()
    fresh = _widget(ai_engine_factory=lambda: engine)
    fresh.set_person("Ravi", ref_chart, profile_id=pid)
    assert "month." in fresh.narrative.toPlainText()
    assert fresh.narrative_note.text().startswith("Saved with the profile")


def test_main_window_monthly_tab(qapp):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        win.name_input.setText("Tester")
        win._on_calculate()
        assert win.monthly_horoscope.report is not None
        assert "for Tester" in win.monthly_horoscope.title.text()
    finally:
        win.close()
        win.deleteLater()
