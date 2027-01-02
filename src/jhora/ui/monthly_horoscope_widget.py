"""Dashboard → Monthly Horoscope: one month, a coloured calendar and detail."""

from __future__ import annotations

import calendar
from datetime import date
from html import escape
from typing import Callable, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QLabel,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)

from jhora.calc import daily_planner as dp
from jhora.calc import monthly_horoscope as mh
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.ui import theme
from jhora.ui.daily_planner_widget import RATING_COLOR
from jhora.ui.narrative_panel import NarrativeMixin
from jhora.ui.yearly_horoscope_widget import AMBER, MONTH_COLOR


def _dm(d: date) -> str:
    return f"{d.day} {d:%b}"


class MonthlyHoroscopeWidget(NarrativeMixin, QWidget):
    """Month picker, day calendar and the full monthly report."""

    NARRATIVE_KIND = narrative_store.MONTHLY

    def __init__(self, parent=None, today: Optional[Callable] = None,
                 ai_engine_factory: Optional[Callable] = None,
                 location_fn: Optional[Callable] = None):
        """``location_fn() -> PlannerLocation | None`` supplies the place
        for day colours and lunation dates (the Daily Horoscope's choice);
        None uses the birth place."""
        super().__init__(parent)
        self._today = today or date.today
        self._location_fn = location_fn
        self._init_narrative(ai_engine_factory)
        self._chart: Optional[ChartData] = None
        self._name = ""
        self._individual = True
        self.report: Optional[mh.MonthlyReport] = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(10)

        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("plannerGreeting")
        top.addWidget(self.title, 1)
        self.prev_btn = QPushButton("◀")
        self.next_btn = QPushButton("▶")
        for b, step, tip in ((self.prev_btn, -1, "Previous month"),
                             (self.next_btn, 1, "Next month")):
            b.setFixedSize(36, 36)
            b.setStyleSheet("padding: 0; font-size: 14px;")
            b.setToolTip(tip)
            b.clicked.connect(lambda _c, s=step: self._shift(s))
        self.month_combo = QComboBox()
        for m in range(1, 13):
            self.month_combo.addItem(calendar.month_name[m], m)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(1800, 2400)
        self.year_spin.setFixedWidth(90)
        start = self._today()
        self.month_combo.setCurrentIndex(start.month - 1)
        self.year_spin.setValue(start.year)
        self.month_combo.currentIndexChanged.connect(lambda _i: self.refresh())
        self.year_spin.valueChanged.connect(lambda _v: self.refresh())
        top.addWidget(self.prev_btn)
        top.addWidget(self.month_combo)
        top.addWidget(self.year_spin)
        top.addWidget(self.next_btn)
        top.addWidget(self._make_ai_button(
            "Have the AI write this month's horoscope as prose, using only "
            "the computed report (provider and model from Settings → AI)"))
        lay.addLayout(top)

        self.subtitle = QLabel()
        self.subtitle.setObjectName("plannerHeadline")
        self.subtitle.setWordWrap(True)
        self.subtitle.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.subtitle)

        cal = QGridLayout()
        cal.setSpacing(4)
        for col, letter in enumerate("SMTWTFS"):
            head = QLabel(letter)
            head.setAlignment(Qt.AlignmentFlag.AlignCenter)
            head.setObjectName("plannerLegend")
            cal.addWidget(head, 0, col)
        self.day_cells: List[QLabel] = []
        for i in range(42):
            cell = QLabel()
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell.setFixedSize(44, 30)
            cal.addWidget(cell, 1 + i // 7, i % 7)
            self.day_cells.append(cell)
        cal_row = QHBoxLayout()
        cal_row.addLayout(cal)
        legend = QLabel(
            f"<span style='color:{theme.GREEN}'>●</span> Good day<br>"
            f"<span style='color:{AMBER}'>●</span> Mixed day<br>"
            f"<span style='color:{theme.RED}'>●</span> Go carefully<br>"
            "<br>Days rated like the Daily Horoscope: Tara Bala and "
            "Chandra Bala at sunrise, at the Daily Horoscope's location.")
        legend.setObjectName("plannerLegend")
        legend.setWordWrap(True)
        legend.setMaximumWidth(260)
        cal_row.addSpacing(12)
        cal_row.addWidget(legend, 0, Qt.AlignmentFlag.AlignTop)
        cal_row.addStretch(1)
        lay.addLayout(cal_row)

        self._build_narrative_views(lay, "plannerDetail")
        self._render_empty()

    # ── public ──

    def set_person(self, name: str, chart: Optional[ChartData],
                   individual: bool = True,
                   profile_id: Optional[int] = None):
        self._name = name.strip()
        self._chart = chart
        self._individual = individual
        self._profile_id = profile_id
        self.refresh()

    @property
    def year(self) -> int:
        return self.year_spin.value()

    @property
    def month(self) -> int:
        return self.month_combo.currentData()

    def set_month(self, year: int, month: int):
        self.year_spin.blockSignals(True)
        self.month_combo.blockSignals(True)
        self.year_spin.setValue(year)
        self.month_combo.setCurrentIndex(month - 1)
        self.year_spin.blockSignals(False)
        self.month_combo.blockSignals(False)
        self.refresh()

    def refresh(self):
        if self._chart is None:
            self._render_empty()
            return
        loc = None
        if self._location_fn is not None:
            try:
                loc = self._location_fn()
            except Exception:
                loc = None
        try:
            if loc is not None:
                self.report = mh.monthly_report(
                    self._chart, self.year, self.month, loc.latitude,
                    loc.longitude, loc.tz, loc.label)
            else:
                self.report = mh.monthly_report(self._chart, self.year,
                                                self.month)
        except Exception as e:
            self.report = None
            self._render_empty(f"Could not build the monthly horoscope: {e}")
            return
        self._render()

    # ── internals ──

    def _shift(self, months: int):
        total = self.year * 12 + self.month - 1 + months
        self.set_month(total // 12, total % 12 + 1)

    def _month_name(self) -> str:
        return f"{calendar.month_name[self.month]} {self.year}"

    def _render_empty(self, message: str = ""):
        self.title.setText(f"{self._month_name()} Monthly Horoscope")
        self.subtitle.setText(
            escape(message) if message else
            "Calculate a chart, or pick a profile, to see the monthly "
            "horoscope.")
        for cell in self.day_cells:
            cell.setText("")
            cell.setStyleSheet("")
            cell.setToolTip("")
        self._clear_narrative_views()

    def _render(self):
        r = self.report
        assert r is not None
        whose = f" for {escape(self._name)}" if self._name else ""
        self.title.setText(f"{r.name} Monthly Horoscope{whose}")
        oc = MONTH_COLOR[r.outlook.rating]
        self.subtitle.setText(
            f"<b style='color:{oc}'>{r.outlook.rating.value} month</b> · "
            f"Moon sign <b>{r.moon_sign.full_name}</b> · "
            f"<span style='color:{theme.GREEN}'>"
            f"{r.count(dp.DayRating.GREEN)} good</span>, "
            f"<span style='color:{AMBER}'>"
            f"{r.count(dp.DayRating.AMBER)} mixed</span>, "
            f"<span style='color:{theme.RED}'>"
            f"{r.count(dp.DayRating.RED)} careful</span> days")
        lead = (date(r.year, r.month, 1).weekday() + 1) % 7  # Sunday first
        today = self._today()
        for i, cell in enumerate(self.day_cells):
            n = i - lead
            if 0 <= n < len(r.days):
                d = r.days[n]
                ring = (f"border:2px solid {theme.TEXT};" if d.day == today
                        else "border:2px solid transparent;")
                cell.setText(str(d.day.day))
                cell.setStyleSheet(
                    f"background:{RATING_COLOR[d.rating]}; color:#10131c; "
                    f"border-radius:8px; font-weight:600; {ring}")
                cell.setToolTip(
                    f"{d.day:%A %d %b}: {d.rating.value}\n"
                    f"Moon in {dp.nakshatra_name(d.nakshatra)}\n"
                    f"Tara: {d.tara.value} · Chandra Bala: "
                    f"{d.chandra_bala.value}")
            else:
                cell.setText("")
                cell.setStyleSheet("")
                cell.setToolTip("")
        self.detail.setHtml(self._html(r))
        self._show_narrative()

    # ── AI narrative hooks ──

    def _period(self) -> int:
        return narrative_store.month_period(self.year, self.month)

    def _period_text(self, period: int) -> str:
        return f"{calendar.month_name[period % 100]} {period // 100}"

    def _narrative_hint(self) -> str:
        return ("Click ✦ AI Narrative to have the AI write this month's "
                "horoscope as a readable story. It uses only the computed "
                "report, with the provider and model from Settings → AI.")

    def _narrative_request(self):
        facts = mh.report_facts(self.report)
        subject = self._name or ("you" if self._individual else "the chart")
        chart, individual = self._chart, self._individual
        return lambda engine, on_token: engine.monthly_narrative(
            chart, facts, subject, individual, on_token=on_token)

    # ── report HTML ──

    def _html(self, r: mh.MonthlyReport) -> str:
        gold, dim = theme.GOLD, theme.DIM
        out = ["<div style='font-size:14px'>",
               f"<h3 style='color:{gold};margin:0'>Highlights</h3><ul>"]
        out += [f"<li>{escape(h)}</li>" for h in r.highlights]
        out.append("</ul>")

        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>Dasa "
                   "periods (Vimshottari)</h3><table cellpadding='4'>"
                   f"<tr style='color:{dim}'><td>Period</td><td>Lord</td>"
                   "<td>From</td><td>To</td><td>Brings up</td></tr>")
        for d in r.dasas:
            out.append(f"<tr><td>{d.level}</td><td><b>{d.lord}</b></td>"
                       f"<td>{d.start:%d %b %Y}</td><td>{d.end:%d %b %Y}"
                       f"</td><td>{escape(d.themes)}</td></tr>")
        out.append("</table>")

        def verdict(p) -> str:
            c = theme.GREEN if p.favourable else theme.RED
            word = "favourable" if p.favourable else "difficult"
            return (f"<span style='color:{c}'>{p.house_from_moon} "
                    f"({word})</span>")

        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>Planets as "
                   "the month opens</h3><table cellpadding='4'>"
                   f"<tr style='color:{dim}'><td>Planet</td><td>Sign</td>"
                   "<td>From Moon</td><td>From Lagna</td>"
                   "<td>Area of life (from Lagna)</td></tr>")
        for p in r.placements:
            retro = " ℞" if p.retrograde and not p.planet.is_node else ""
            out.append(f"<tr><td><b>{p.planet.name.title()}</b>{retro}</td>"
                       f"<td>{p.sign.full_name}</td><td>{verdict(p)}</td>"
                       f"<td>{p.house_from_lagna}</td>"
                       f"<td>{escape(p.theme)}</td></tr>")
        out.append("</table>")

        events = [(p.day, f"<b>{p.planet.name.title()}</b> enters "
                   f"{p.sign.full_name}", verdict(p),
                   escape(p.theme)) for p in r.ingresses]
        events += [(s.day, f"<b>{s.planet.name.title()}</b> turns "
                    f"{s.direction}", s.sign.full_name, "")
                   for s in r.stations]
        events += [(x.day, f"<b>{x.kind}</b>", f"{x.sign.full_name}, "
                    f"house {x.house_from_moon} from Moon", "")
                   for x in r.lunations]
        if events:
            out.append(f"<h3 style='color:{gold};margin-bottom:2px'>Dates "
                       "this month</h3><table cellpadding='4'>"
                       f"<tr style='color:{dim}'><td>Date</td><td>Event"
                       "</td><td>House from Moon / sign</td>"
                       "<td>Area of life</td></tr>")
            for day, what, where, area in sorted(events,
                                                 key=lambda e: e[0]):
                out.append(f"<tr><td>{_dm(day)}</td><td>{what}</td>"
                           f"<td>{where}</td><td>{area}</td></tr>")
            out.append("</table>")

        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>Days</h3>")
        best = ", ".join(_dm(d) for d in r.best_days) or "none"
        careful = ", ".join(_dm(d) for d in r.careful_days) or "none"
        out.append(f"<p style='margin-top:2px'><span style='color:"
                   f"{theme.GREEN}'>Good days:</span> {best}<br>"
                   f"<span style='color:{theme.RED}'>Go carefully:</span> "
                   f"{careful}</p>")
        where = escape(r.place) if r.place else "the birth place"
        out.append(f"<p style='color:{dim}'>Numbers are houses from the "
                   "natal Moon unless marked. Favourable houses from the "
                   "Moon follow Phaladeepika; Rahu and Ketu 3, 6, 11. Day "
                   f"colours and Moon dates use local time for {where}; "
                   "planet change dates come from a daily scan and can be "
                   "a day off near midnight.</p></div>")
        return "".join(out)
