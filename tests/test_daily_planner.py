"""Reports → Daily Planner: personal day rating (Tara + Chandra Bala)."""

import os
import sys
from datetime import date

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.calc import daily_planner as dp
from jhora.calc.muhurta import ChandraBala, Tara
from jhora.types.nakshatra import Nakshatra
from jhora.types.rasi import Rasi

SWATI_MID = 14 * 360 / 27 + 6.0  # natal Moon in Swati (Libra)
PORTLAND = (45.5234, -122.6762, -8.0)


# ── rating rule ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("tara, chandra, rating", [
    (Tara.SAMPAT, ChandraBala.GOOD, dp.DayRating.GREEN),
    (Tara.SAMPAT, ChandraBala.NEUTRAL, dp.DayRating.AMBER),
    (Tara.SAMPAT, ChandraBala.BAD, dp.DayRating.AMBER),
    (Tara.JANMA, ChandraBala.GOOD, dp.DayRating.AMBER),
    (Tara.JANMA, ChandraBala.NEUTRAL, dp.DayRating.AMBER),
    (Tara.JANMA, ChandraBala.BAD, dp.DayRating.RED),
    (Tara.NIDHANA, ChandraBala.GOOD, dp.DayRating.AMBER),
    (Tara.VIPAT, ChandraBala.NEUTRAL, dp.DayRating.RED),
    (Tara.PRATYARI, ChandraBala.BAD, dp.DayRating.RED),
])
def test_rating_rule(tara, chandra, rating):
    assert dp._rating(dp._score(tara, chandra)) is rating


@pytest.mark.parametrize("day_rasi, house, grade", [
    (Rasi.LIBRA, 1, ChandraBala.GOOD), (Rasi.SCORPIO, 2, ChandraBala.NEUTRAL),
    (Rasi.CAPRICORN, 4, ChandraBala.BAD), (Rasi.TAURUS, 8, ChandraBala.BAD),
    (Rasi.CANCER, 10, ChandraBala.GOOD), (Rasi.VIRGO, 12, ChandraBala.BAD),
])
def test_chandra_bala_counts_from_moon_sign(day_rasi, house, grade):
    assert dp._chandra_bala(day_rasi, Rasi.LIBRA) == (grade, house)


def test_every_nakshatra_has_a_class_and_guidance():
    assert set(dp.NAKSHATRA_CLASS) == set(Nakshatra)
    assert set(dp.NAKSHATRA_CLASS.values()) == set(dp.CLASS_GUIDANCE)
    assert set(dp.TARA_MEANING) == set(Tara)


@pytest.mark.parametrize("hours, text", [
    (6.5, "06:30"), (11.999, "12:00"), (0.0, "00:00"), (24.75, "00:45+1"),
])
def test_format_hours(hours, text):
    assert dp.format_hours(hours) == text


# ── week ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("day", [date(2026, 12, 27), date(2027, 1, 1),
                                 date(2027, 1, 2)])
def test_week_runs_sunday_to_saturday(day):
    week = dp.week_of(day)
    assert week[0] == date(2026, 12, 27) and week[0].weekday() == 6
    assert week[-1] == date(2027, 1, 2) and len(week) == 7


def _info(d, rating, score, tara):
    return dp.DayRatingInfo(d, rating, score, Nakshatra.ASVINI, Rasi.ARIES,
                            tara, ChandraBala.GOOD, 1)


def test_best_day_prefers_stronger_tara_then_earlier():
    week = [
        _info(date(2027, 1, 3), dp.DayRating.AMBER, 1, Tara.SAMPAT),
        _info(date(2027, 1, 4), dp.DayRating.GREEN, 2, Tara.SAMPAT),
        _info(date(2027, 1, 5), dp.DayRating.GREEN, 2, Tara.PARAMA_MITRA),
        _info(date(2027, 1, 6), dp.DayRating.GREEN, 2, Tara.PARAMA_MITRA),
    ]
    assert dp.best_day(week) == date(2027, 1, 5)


def test_no_best_day_without_green():
    week = [_info(date(2027, 1, 3), dp.DayRating.AMBER, 1, Tara.SAMPAT)]
    assert dp.best_day(week) is None


# ── real ephemeris ───────────────────────────────────────────────────────

def test_new_year_2027_moon_in_swati_is_janma():
    """Sunrise 1 Jan 2027 in Portland: Moon in Swati (Libra)."""
    info = dp.rate_day(date(2027, 1, 1), SWATI_MID, *PORTLAND)
    assert info.nakshatra is Nakshatra.SWATI
    assert info.moon_rasi is Rasi.LIBRA
    assert info.tara is Tara.JANMA
    assert info.chandra_bala is ChandraBala.GOOD and info.chandra_house == 1
    assert info.rating is dp.DayRating.AMBER


def test_rate_week_uses_per_day_timezone():
    seen = []

    def tz(d):
        seen.append(d)
        return -8.0

    week = dp.rate_week(date(2027, 1, 1), SWATI_MID, 45.5, -122.7, tz)
    assert [w.day for w in week] == dp.week_of(date(2027, 1, 1))
    assert seen == dp.week_of(date(2027, 1, 1))


def test_plan_day_timings_are_ordered():
    plan = dp.plan_day(date(2027, 1, 1), SWATI_MID, *PORTLAND)
    assert plan.weekday_name == "Friday"
    assert 7.5 < plan.sunrise < 8.2 and 16.3 < plan.sunset < 17.0
    assert plan.sunrise < plan.abhijit.start < plan.abhijit.end < plan.sunset
    assert plan.abhijit.end - plan.abhijit.start == pytest.approx(0.8, abs=.02)
    kinds = {w.kind for w in plan.avoid}
    assert {"Rahu Kalam", "Gulika Kalam", "Yama Gandam",
            "Durmuhurta"} <= kinds
    assert [w.start for w in plan.avoid] == sorted(w.start
                                                   for w in plan.avoid)
    assert plan.nakshatra_class == "Chara"
    assert "Swati" in plan.insight and "Rahu" in plan.insight


# ── GUI ──────────────────────────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_widget_empty_until_chart(qapp):
    from jhora.ui.daily_planner_widget import DailyPlannerWidget
    w = DailyPlannerWidget(today=lambda: date(2027, 1, 1))
    assert "Calculate a chart" in w.headline.text()
    assert not any(b.isEnabled() for b in w.day_buttons)
    w.set_person("Abhi", None)
    assert not w.today_btn.isEnabled()


def test_widget_shows_week_and_navigates(qapp, ref_chart):
    from jhora.ui.daily_planner_widget import DailyPlannerWidget
    w = DailyPlannerWidget(today=lambda: date(2027, 1, 1))
    w.set_person("Abhi", ref_chart, "Chennai")
    assert w.greeting.text().endswith(", Abhi")
    assert w.plan.info.rating.value in w.headline.text()
    assert "today" in w.headline.text()
    assert [b.isChecked() for b in w.day_buttons] == [False] * 5 + [True,
                                                                    False]
    assert all(b.text().endswith(str(d.day.day))
               for b, d in zip(w.day_buttons, w.week))
    assert "Chennai" in w.footer.text()

    w.day_buttons[0].click()
    assert w.selected_day == date(2026, 12, 27)
    assert "Sun 27 Dec 2026" in w.headline.text()
    w.next_btn.click()
    assert w.selected_day == date(2027, 1, 3)
    assert w.week[0].day == date(2027, 1, 3)
    w.today_btn.click()
    assert w.selected_day == date(2027, 1, 1)


def test_main_window_reports_page(qapp):
    from jhora.ui.main_window import MainWindow
    win = MainWindow()
    try:
        labels = [win.nav_list.item(i).text()
                  for i in range(win.nav_list.count())]
        idx = next(i for i, t in enumerate(labels) if t.endswith("Reports"))
        win.name_input.setText("Tester")
        win._on_calculate()
        win.nav_list.setCurrentRow(idx)
        assert win.page_stack.currentWidget().widget(0) is win.daily_planner
        assert win.daily_planner.plan is not None
        assert win.daily_planner.greeting.text().endswith(", Tester")
    finally:
        win.close()
        win.deleteLater()


# ── current location ─────────────────────────────────────────────────────

@pytest.mark.parametrize("city_east, system, expected", [
    (-7.0, "America/Los_Angeles", "America/Los_Angeles"),  # summer offset
    (-8.0, "America/Los_Angeles", "America/Los_Angeles"),  # winter offset
    (-5.0, "America/Los_Angeles", "-0500"),                # elsewhere
    (5.5, "Asia/Kolkata", "Asia/Kolkata"),
    (1.0, "+0530", "+0100"),                               # no IANA name
])
def test_tz_for_city(city_east, system, expected):
    from jhora.ui.daily_planner_widget import tz_for_city
    assert tz_for_city(city_east, system) == expected


def test_system_timezone_prefers_iana(monkeypatch):
    from jhora.ui.daily_planner_widget import system_timezone
    monkeypatch.setenv("TZ", "Asia/Kolkata")
    assert system_timezone() == "Asia/Kolkata"


def _planner(qapp, **kw):
    from jhora.ui.daily_planner_widget import DailyPlannerWidget
    return DailyPlannerWidget(today=lambda: date(2027, 1, 1), **kw)


def test_current_location_drives_times(qapp, ref_chart):
    from jhora.ui.daily_planner_widget import BIRTH, CURRENT
    w = _planner(qapp)
    w.set_person("Abhi", ref_chart, "Chennai")
    assert w.mode == BIRTH
    birth_sunrise = w.plan.sunrise  # Chennai, IST
    assert 6.0 < birth_sunrise < 7.0

    w.loc_lat.setText("")
    w.location_mode.setCurrentIndex(1)
    assert w.mode == CURRENT and w.current_box.isVisibleTo(w)
    assert w.plan is None and "current location" in w.headline.text()

    w.set_current_location(45.5234, -122.6762, "America/Los_Angeles",
                           "Portland, Oregon")
    assert 7.5 < w.plan.sunrise < 8.2  # Portland, PST
    assert "Portland, Oregon" in w.footer.text()
    assert "current location" in w.footer.text()

    w.location_mode.setCurrentIndex(0)
    assert w.plan.sunrise == pytest.approx(birth_sunrise)
    assert "birth place" in w.footer.text()


def test_current_location_uses_dst_for_the_day(qapp, ref_chart):
    w = _planner(qapp)
    w.set_person("Abhi", ref_chart)
    w.set_current_location(45.5234, -122.6762, "America/Los_Angeles")
    assert w._tz_for(date(2027, 1, 1)) == -8.0
    assert w._tz_for(date(2027, 7, 1)) == -7.0


def test_current_location_is_remembered(qapp, ref_chart):
    from jhora.ui.daily_planner_widget import CURRENT
    w = _planner(qapp)
    w.set_current_location(40.7128, -74.006, "America/New_York", "New York")
    again = _planner(qapp)
    assert again.mode == CURRENT
    assert again.loc_city.text() == "New York"
    assert again.loc_lat.text() == "40.7128"
    assert again.loc_tz.text() == "America/New_York"
    again.set_person("Abhi", ref_chart)
    assert again.location().label == "New York"


def test_bad_current_location_is_rejected(qapp, ref_chart):
    w = _planner(qapp)
    w.set_person("Abhi", ref_chart)
    w.set_current_location(95.0, 10.0, "+0100")
    assert w.location() is None and w.plan is None


def test_city_search_fills_current_location(qapp, ref_chart, monkeypatch):
    from jhora.io.atlas import AtlasCity, StaticAtlasReader
    monkeypatch.setenv("TZ", "Europe/London")
    atlas = StaticAtlasReader([AtlasCity("Berlin", 52.52, 13.405, 2.0, "DE",
                                         "Berlin", "Germany")])
    w = _planner(qapp, atlas_factory=lambda: atlas)
    w.set_person("Abhi", ref_chart)
    w.location_mode.setCurrentIndex(1)
    w.loc_city.setText("Berl")
    w.loc_find.click()
    assert w.loc_results.count() == 1 and not w.loc_results.isHidden()
    w._on_location_city_picked(w.loc_results.item(0))
    assert w.loc_results.isHidden()
    assert w.loc_lat.text() == "52.5200"
    assert w.loc_tz.text() == "+0200"  # not the computer's zone
    assert w.location().label == "Berlin, Berlin, Germany"
    assert w.plan is not None


def test_city_search_no_match(qapp):
    from jhora.io.atlas import StaticAtlasReader
    w = _planner(qapp, atlas_factory=lambda: StaticAtlasReader([]))
    w.location_mode.setCurrentIndex(1)
    w.loc_city.setText("Nowhere")
    w._on_location_find()
    assert "No cities match" in w.loc_results.item(0).text()
    w._on_location_city_picked(w.loc_results.item(0))  # ignored
