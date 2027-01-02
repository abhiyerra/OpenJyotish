"""Dashboard → Daily Horoscope: greeting, day colour, week strip, day detail
and an optional AI narrative of the day."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date as Date, datetime, timedelta
from html import escape
from typing import Callable, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QPushButton,
                             QToolButton, QVBoxLayout, QWidget)

from jhora.calc import daily_planner as dp
from jhora.charts.chart import ChartBuilder, ChartData
from jhora.core.database import get_preference, set_preference
from jhora.io import narratives as narrative_store
from jhora.types.graha import Graha
from jhora.ui import theme
from jhora.ui.narrative_panel import NarrativeMixin

AMBER = "#e3a83b"
RATING_COLOR = {
    dp.DayRating.GREEN: theme.GREEN,
    dp.DayRating.AMBER: AMBER,
    dp.DayRating.RED: theme.RED,
}


LOCATION_PREF = "planner_location"
BIRTH, CURRENT = "birth", "current"


@dataclass(frozen=True)
class PlannerLocation:
    """Where the planner's times are computed (east-positive lon)."""
    latitude: float
    longitude: float
    tz: str  # anything ChartBuilder._parse_tz reads; IANA keeps DST right
    label: str


def _valid_zone(name: str) -> bool:
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo(name)
        return True
    except Exception:
        return False


def system_timezone() -> str:
    """This computer's zone as an IANA name when it can be found (so DST
    follows the date), else its current offset as '+HHMM'."""
    env = os.environ.get("TZ", "").lstrip(":")
    if "/" in env and _valid_zone(env):
        return env
    try:
        target = os.path.realpath("/etc/localtime")
        if "zoneinfo/" in target:
            name = target.split("zoneinfo/", 1)[1]
            if _valid_zone(name):
                return name
    except OSError:
        pass
    off = datetime.now().astimezone().utcoffset()
    hours = off.total_seconds() / 3600 if off else 0.0
    return ChartBuilder.format_tz(hours)


def tz_for_city(city_east: float, system_zone: str) -> str:
    """Timezone text for a picked atlas city.

    Atlas offsets are a single fixed number, so a city in the computer's
    own zone (same offset in January or July) gets the IANA name for
    correct DST; anywhere else gets the fixed offset."""
    if "/" in system_zone:
        year = datetime.now().year
        for month in (1, 7):
            ref = datetime(year, month, 15, 12)
            if abs(-ChartBuilder._parse_tz(system_zone, ref)
                   - city_east) < 1e-6:
                return system_zone
    return ChartBuilder.format_tz(city_east)


def greeting_for(hour: int) -> str:
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


class DailyPlannerWidget(NarrativeMixin, QWidget):
    """Daily Horoscope: personal day rating for the loaded chart's owner."""

    NARRATIVE_KIND = narrative_store.DAILY

    def __init__(self, parent=None, today=None,
                 atlas_factory: Optional[Callable] = None,
                 ai_engine_factory: Optional[Callable] = None):
        super().__init__(parent)
        self._init_narrative(ai_engine_factory)
        self._today = today or Date.today  # injectable for tests
        self._atlas_factory = atlas_factory
        self._chart: Optional[ChartData] = None
        self._name = ""
        self._place = ""
        self._individual = True
        self._loc: Optional[PlannerLocation] = None
        self._day: Date = self._today()
        self.week: List[dp.DayRatingInfo] = []
        self.plan: Optional[dp.DayPlan] = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(10)

        self.greeting = QLabel()
        self.greeting.setObjectName("plannerGreeting")
        lay.addWidget(self.greeting)
        self.headline = QLabel()
        self.headline.setObjectName("plannerHeadline")
        self.headline.setTextFormat(Qt.TextFormat.RichText)
        self.headline.setWordWrap(True)
        lay.addWidget(self.headline)

        self._build_location_row(lay)

        strip = QHBoxLayout()
        strip.setSpacing(6)
        self.prev_btn = QPushButton("◀")
        self.prev_btn.setToolTip("Previous week")
        self.prev_btn.setFixedSize(36, 36)
        self.prev_btn.setStyleSheet("padding: 0; font-size: 14px;")
        self.prev_btn.clicked.connect(lambda: self._shift(-7))
        strip.addWidget(self.prev_btn)
        self.day_buttons: List[QToolButton] = []
        for i in range(7):
            b = QToolButton()
            b.setObjectName("plannerDay")
            b.setCheckable(True)
            b.setFixedSize(58, 70)
            b.clicked.connect(lambda _c, i=i: self._select_index(i))
            strip.addWidget(b)
            self.day_buttons.append(b)
        self.next_btn = QPushButton("▶")
        self.next_btn.setToolTip("Next week")
        self.next_btn.setFixedSize(36, 36)
        self.next_btn.setStyleSheet("padding: 0; font-size: 14px;")
        self.next_btn.clicked.connect(lambda: self._shift(7))
        strip.addWidget(self.next_btn)
        self.today_btn = QPushButton("Today")
        self.today_btn.clicked.connect(self.go_today)
        strip.addWidget(self.today_btn)
        strip.addStretch(1)
        strip.addWidget(self._make_ai_button(
            "Have the AI write this day's horoscope as prose, using only "
            "the computed day (provider and model from Settings → AI)"))
        lay.addLayout(strip)

        legend = QLabel(
            f"<span style='color:{theme.GREEN}'>●</span> Good &nbsp; "
            f"<span style='color:{AMBER}'>●</span> Mixed &nbsp; "
            f"<span style='color:{theme.RED}'>●</span> Weak &nbsp; "
            f"<span style='color:{theme.TEXT}'>▢</span> today &nbsp; "
            "★ best day of the week")
        legend.setObjectName("plannerLegend")
        lay.addWidget(legend)

        self._build_narrative_views(lay, "plannerDetail")

        self.footer = QLabel()
        self.footer.setObjectName("plannerFooter")
        self.footer.setWordWrap(True)
        lay.addWidget(self.footer)

        self._load_location_pref()
        self._render_empty()

    # ── location ──

    def _build_location_row(self, lay: QVBoxLayout):
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(QLabel("Location:"))
        self.location_mode = QComboBox()
        self.location_mode.addItem("Birth place", BIRTH)
        self.location_mode.addItem("Current location", CURRENT)
        self.location_mode.setToolTip(
            "Where sunrise, Rahu Kalam and the other times are computed")
        self.location_mode.currentIndexChanged.connect(
            self._on_location_mode_changed)
        row.addWidget(self.location_mode)

        self.current_box = QWidget()
        box = QHBoxLayout(self.current_box)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)
        self.loc_city = QLineEdit()
        self.loc_city.setPlaceholderText("City")
        self.loc_city.setMinimumWidth(140)
        self.loc_city.returnPressed.connect(self._on_location_find)
        box.addWidget(self.loc_city)
        self.loc_find = QPushButton("Find")
        self.loc_find.clicked.connect(self._on_location_find)
        box.addWidget(self.loc_find)
        self.loc_lat = QLineEdit()
        self.loc_lat.setPlaceholderText("Lat")
        self.loc_lat.setFixedWidth(80)
        self.loc_lon = QLineEdit()
        self.loc_lon.setPlaceholderText("Lon (E+)")
        self.loc_lon.setFixedWidth(90)
        self.loc_tz = QLineEdit()
        self.loc_tz.setPlaceholderText("TZ")
        self.loc_tz.setFixedWidth(170)
        self.loc_tz.setToolTip(
            "UTC offset such as -0800, or a zone name such as "
            "America/Los_Angeles (follows daylight saving)")
        for label, edit in (("Lat", self.loc_lat), ("Lon", self.loc_lon),
                            ("TZ", self.loc_tz)):
            box.addWidget(QLabel(label))
            box.addWidget(edit)
            edit.editingFinished.connect(self._on_location_edited)
        self.loc_system_tz = QPushButton("System TZ")
        self.loc_system_tz.setToolTip("Use this computer's timezone")
        self.loc_system_tz.clicked.connect(self._on_use_system_tz)
        box.addWidget(self.loc_system_tz)
        row.addWidget(self.current_box)
        row.addStretch(1)
        lay.addLayout(row)

        self.loc_results = QListWidget()
        self.loc_results.setMaximumHeight(140)
        self.loc_results.setHidden(True)
        self.loc_results.itemClicked.connect(self._on_location_city_picked)
        self.loc_results.itemActivated.connect(self._on_location_city_picked)
        lay.addWidget(self.loc_results)

    def _load_location_pref(self):
        try:
            saved = json.loads(get_preference(LOCATION_PREF) or "{}")
        except (TypeError, ValueError):
            saved = {}
        for edit, key in ((self.loc_city, "city"), (self.loc_lat, "lat"),
                          (self.loc_lon, "lon"), (self.loc_tz, "tz")):
            edit.setText(str(saved.get(key, "")))
        if not self.loc_tz.text():
            self.loc_tz.setText(system_timezone())
        self.location_mode.blockSignals(True)
        self.location_mode.setCurrentIndex(
            1 if saved.get("mode") == CURRENT else 0)
        self.location_mode.blockSignals(False)
        self.current_box.setVisible(self.mode == CURRENT)

    def _save_location_pref(self):
        set_preference(LOCATION_PREF, json.dumps({
            "mode": self.mode,
            "city": self.loc_city.text().strip(),
            "lat": self.loc_lat.text().strip(),
            "lon": self.loc_lon.text().strip(),
            "tz": self.loc_tz.text().strip(),
        }))

    @property
    def mode(self) -> str:
        return self.location_mode.currentData()

    def set_current_location(self, lat: float, lon: float, tz: str,
                             city: str = ""):
        """Switch to Current location with these values (and save)."""
        self.loc_city.setText(city)
        self.loc_city.setCursorPosition(0)
        self.loc_lat.setText(f"{lat:.4f}")
        self.loc_lon.setText(f"{lon:.4f}")
        self.loc_tz.setText(tz)
        if self.mode != CURRENT:
            self.location_mode.setCurrentIndex(1)  # saves + refreshes
        else:
            self._on_location_edited()

    def _on_location_mode_changed(self, _index: int):
        self.current_box.setVisible(self.mode == CURRENT)
        if self.mode != CURRENT:
            self.loc_results.setHidden(True)
        self._save_location_pref()
        self.refresh()

    def _on_location_edited(self):
        self._save_location_pref()
        self.refresh()

    def _on_use_system_tz(self):
        self.loc_tz.setText(system_timezone())
        self._on_location_edited()

    def _on_location_find(self):
        text = self.loc_city.text().strip()
        self.loc_results.clear()
        if len(text) < 2:
            self.loc_results.setHidden(True)
            return
        try:
            if self._atlas_factory is not None:
                atlas = self._atlas_factory()
            else:
                from jhora.io.atlas import open_default_atlas
                atlas = open_default_atlas()
            cities = atlas.search(text, max_results=15) if atlas else []
        except Exception:
            cities = []
        for city in cities:
            item = QListWidgetItem(
                f"{city.display_name}  —  {city.latitude:.2f}, "
                f"{city.longitude:.2f}")
            item.setData(Qt.ItemDataRole.UserRole, city)
            self.loc_results.addItem(item)
        if not cities:
            self.loc_results.addItem(f"No cities match '{text}'.")
        self.loc_results.setHidden(False)

    def _on_location_city_picked(self, item: QListWidgetItem):
        city = item.data(Qt.ItemDataRole.UserRole)
        if city is None:
            return
        self.loc_results.setHidden(True)
        self.set_current_location(
            city.latitude, city.longitude,
            tz_for_city(city.tz_offset, system_timezone()),
            city.display_name)

    def location(self) -> Optional[PlannerLocation]:
        """The active location, or None when Current is incomplete."""
        if self.mode == CURRENT:
            try:
                lat = float(self.loc_lat.text())
                lon = float(self.loc_lon.text())
            except ValueError:
                return None
            tz = self.loc_tz.text().strip()
            if not tz or not -90 <= lat <= 90 or not -180 <= lon <= 180:
                return None
            label = self.loc_city.text().strip() or f"{lat:.2f}, {lon:.2f}"
            return PlannerLocation(lat, lon, tz, label)
        if self._chart is None:
            return None
        cd = self._chart
        return PlannerLocation(
            cd.latitude, cd.longitude, cd.timezone,
            self._place or f"{cd.latitude:.2f}, {cd.longitude:.2f}")

    # ── public ──

    @property
    def report(self) -> Optional[dp.DayPlan]:  # NarrativeMixin's report
        return self.plan

    def set_person(self, name: str, chart: Optional[ChartData],
                   place: str = "", individual: bool = True,
                   profile_id: Optional[int] = None):
        """``individual`` False (a partnership, organization, nation...)
        speaks about the chart by name instead of "you"."""
        self._individual = individual
        self._profile_id = profile_id
        self._name = name.strip()
        self._chart = chart
        self._place = place.strip()
        self.refresh()

    def go_today(self):
        self._day = self._today()
        self.refresh()

    def select_day(self, day: Date):
        self._day = day
        self.refresh()

    @property
    def selected_day(self) -> Date:
        return self._day

    def refresh(self):
        if self._chart is None:
            self._render_empty()
            return
        loc = self.location()
        if loc is None:
            self.week, self.plan = [], None
            self._render_empty(
                "Enter your current location (latitude, longitude and "
                "timezone), or search for a city.")
            return
        self._loc = loc
        moon = self._chart.planets[Graha.MOON].longitude
        try:
            self.week = dp.rate_week(self._day, moon, loc.latitude,
                                     loc.longitude, self._tz_for)
            self.plan = dp.plan_day(self._day, moon, loc.latitude,
                                    loc.longitude, self._tz_for(self._day))
        except Exception as e:  # ephemeris missing, bad tz, ...
            self.week, self.plan = [], None
            self._render_empty(
                f"Could not build the daily horoscope: {e}")
            return
        self._render()

    # ── internals ──

    def _tz_for(self, day: Date) -> float:
        assert self._loc is not None
        noon = datetime(day.year, day.month, day.day, 12)
        return -ChartBuilder._parse_tz(self._loc.tz, noon)

    def _shift(self, days: int):
        self.select_day(self._day + timedelta(days=days))

    def _select_index(self, i: int):
        if i < len(self.week):
            self.select_day(self.week[i].day)

    def _render_empty(self, message: str = ""):
        self.greeting.setText(greeting_for(datetime.now().hour))
        self.headline.setText(
            escape(message) if message else
            "Calculate a chart, or pick a profile, to see the daily "
            "horoscope.")
        for b in self.day_buttons:
            b.setText("")
            b.setStyleSheet("")
            b.setEnabled(False)
            b.setChecked(False)
        for w in (self.prev_btn, self.next_btn, self.today_btn):
            w.setEnabled(False)
        self._clear_narrative_views()
        self.footer.setText("")

    def _render(self):
        plan = self.plan
        assert plan is not None
        info = plan.info
        today = self._today()
        hello = greeting_for(datetime.now().hour)
        if self._individual:
            self.greeting.setText(f"{hello}, {self._name or 'there'}")
            whom = "you"
        else:
            self.greeting.setText(hello)
            whom = escape(self._name) if self._name else "this chart"
        color = RATING_COLOR[info.rating]
        when = ("today" if self._day == today else
                f"on {self._day.strftime('%a %d %b %Y')}")
        article = "an" if info.rating is dp.DayRating.AMBER else "a"
        self.headline.setText(
            f"It's {article} <b style='color:{color}'>{info.rating.value} "
            f"day</b> {when} for {whom}.")

        best = dp.best_day(self.week)
        for b, d in zip(self.day_buttons, self.week):
            c = RATING_COLOR[d.rating]
            star = "★" if d.day == best else " "
            b.setText(f"{star}\n{d.day.strftime('%a')[0]}\n{d.day.day}")
            selected = d.day == self._day
            ring = (theme.GOLD if selected else
                    theme.TEXT if d.day == today else "transparent")
            b.setStyleSheet(
                f"QToolButton {{ background:{c}; color:#10131c; "
                f"border:3px solid {ring}; border-radius:14px; "
                f"font-weight:600; }}")
            b.setChecked(selected)
            b.setEnabled(True)
            b.setToolTip(
                f"{d.day.strftime('%A %d %b')}"
                f"{' (today)' if d.day == today else ''}: {d.rating.value}\n"
                f"Moon in {dp.nakshatra_name(d.nakshatra)} "
                f"({d.moon_rasi.full_name})\n"
                f"Tara: {d.tara.value} · Chandra Bala: "
                f"{d.chandra_bala.value} (house {d.chandra_house})")
        for w in (self.prev_btn, self.next_btn, self.today_btn):
            w.setEnabled(True)

        self.detail.setHtml(self._detail_html(plan))
        self._show_narrative()
        loc = self._loc
        assert loc is not None
        which = ("your current location" if self.mode == CURRENT
                 else "the birth place")
        self.footer.setText(
            f"Times are local clock time for {loc.label} (TZ {loc.tz}), "
            f"{which}. The day's Moon is taken at sunrise (Lahiri).")

    # ── AI narrative hooks ──

    def _period(self) -> int:
        d = self._day
        return narrative_store.day_period(d.year, d.month, d.day)

    def _period_text(self, period: int) -> str:
        return Date(period // 10000, period // 100 % 100,
                    period % 100).strftime("%a %d %b %Y")

    def _writing_text(self, period: int) -> str:
        return f"Writing the horoscope for {self._period_text(period)}…"

    def _narrative_hint(self) -> str:
        return ("Click ✦ AI Narrative to have the AI write this day's "
                "horoscope as a readable story. It uses only the computed "
                "day, with the provider and model from Settings → AI.")

    def _narrative_request(self):
        loc = self._loc
        facts = dp.report_facts(self.plan, self._chart, self.week,
                                loc.label if loc else "")
        subject = self._name or ("you" if self._individual else "the chart")
        chart, individual = self._chart, self._individual
        return lambda engine, on_token: engine.daily_narrative(
            chart, facts, subject, individual, on_token=on_token)

    def _detail_html(self, plan: dp.DayPlan) -> str:
        info = plan.info
        color = RATING_COLOR[info.rating]
        dim = theme.DIM
        nak = dp.nakshatra_name(info.nakshatra)
        tara_ok = ("good" if info.tara.auspicious else
                   "mixed" if info.tara is dp.Tara.JANMA else "weak")
        tara_word, tara_text = dp.TARA_MEANING[info.tara]
        heading = ("Today's insight" if info.day == self._today()
                   else f"Insight for {info.day.strftime('%a %d %b')}")
        avoid_rows = "".join(
            f"<tr><td>{escape(w.kind)}</td><td>{w.text}</td></tr>"
            for w in plan.avoid)
        abhijit_note = (" <span style='color:%s'>(traditionally not used on "
                        "Wednesdays)</span>" % dim
                        if plan.weekday_name == "Wednesday" else "")
        return f"""
<div style='font-size:15px'>
<h3 style='color:{theme.GOLD};margin:0'>{heading}</h3>
<p style='font-size:17px;font-style:italic'>{escape(plan.insight)}</p>
<p style='color:{dim}'>✦ Based on the Moon in {nak} at sunrise</p>

<h3 style='color:{color};margin-bottom:2px'>Why {info.rating.value}?</h3>
<p style='margin-top:2px'>{escape(info.rating.summary)}</p>
<ul>
<li><b>Tara Bala: {info.tara.value}</b> ({tara_word}, {tara_ok}):
    {escape(tara_text)}</li>
<li><b>Chandra Bala: {info.chandra_bala.value}</b>:
    {escape(dp.CHANDRA_MEANING[info.chandra_bala])}; the Moon in
    {info.moon_rasi.full_name} is house {info.chandra_house} from it.</li>
</ul>

<h3 style='color:{theme.GOLD};margin-bottom:2px'>Panchanga</h3>
<table cellpadding='3'>
<tr><td style='color:{dim}'>Vara</td><td>{plan.weekday_name}</td></tr>
<tr><td style='color:{dim}'>Tithi</td>
    <td>{plan.paksha} {escape(plan.tithi)}</td></tr>
<tr><td style='color:{dim}'>Nakshatra</td>
    <td>{nak} ({plan.nakshatra_class})</td></tr>
<tr><td style='color:{dim}'>Yoga</td><td>{escape(plan.yoga)}</td></tr>
<tr><td style='color:{dim}'>Karana</td><td>{escape(plan.karana)}</td></tr>
<tr><td style='color:{dim}'>Sunrise / Sunset</td>
    <td>{dp.format_hours(plan.sunrise)} / {dp.format_hours(plan.sunset)}</td></tr>
</table>

<h3 style='color:{theme.GREEN};margin-bottom:2px'>Best window</h3>
<p style='margin-top:2px'>{plan.abhijit.kind}: {plan.abhijit.text}{abhijit_note}</p>

<h3 style='color:{theme.RED};margin-bottom:2px'>Avoid starting things</h3>
<table cellpadding='3'>{avoid_rows}</table>
</div>"""
