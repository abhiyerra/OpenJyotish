"""Reports → Yearly Horoscope: dasa, slow transits, Sade Sati, Varshaphal."""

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
        reports = win.page_stack.widget(win.page_stack.count() - 1)
        assert reports.tabText(1) == "Yearly Horoscope"
        assert reports.widget(1) is win.yearly_horoscope
        assert win.yearly_horoscope.report is not None
        assert "for Tester" in win.yearly_horoscope.title.text()
    finally:
        win.close()
        win.deleteLater()
