"""Reports → Yearly Horoscope: a calendar-year forecast for the chart."""

from __future__ import annotations

from datetime import date
from html import escape
from typing import Callable, List, Optional

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSpinBox,
                             QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from jhora.calc import yearly_horoscope as yh
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.types.graha import Graha
from jhora.ui import theme
from jhora.ui.richtext import md_document

AMBER = "#e3a83b"
MONTH_COLOR = {
    yh.MonthRating.GOOD: theme.GREEN,
    yh.MonthRating.MIXED: AMBER,
    yh.MonthRating.CHALLENGING: theme.RED,
}

PLANET_NOTES = {
    Graha.JUPITER: "growth, guidance and opportunity",
    Graha.SATURN: "duties, pressure and long-term results",
    Graha.RAHU: "ambition, restlessness and the unfamiliar",
    Graha.KETU: "detachment, loss and inner work",
}


def _d(d: date) -> str:
    return d.strftime("%d %b %Y")


NARRATIVE_HINT = ("Click ✦ AI Narrative to have the AI write this year's "
                  "horoscope as a readable story. It uses only the "
                  "computed report, with the provider and model from "
                  "AI & Learn → Settings.")


class _NarrativeWorker(QThread):
    token = pyqtSignal(str)
    done = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, engine, chart, facts, subject, individual):
        super().__init__()
        self.engine, self.chart, self.facts = engine, chart, facts
        self.subject, self.individual = subject, individual

    def run(self):
        try:
            text = self.engine.yearly_narrative(
                self.chart, self.facts, self.subject, self.individual,
                on_token=self.token.emit)
            self.done.emit(text or "")
        except Exception as e:
            self.error.emit(str(e))


class YearlyHoroscopeWidget(QWidget):
    """Year picker, month strip and the full yearly report."""

    def __init__(self, parent=None, today: Optional[Callable] = None,
                 ai_engine_factory: Optional[Callable] = None):
        super().__init__(parent)
        self._today = today or date.today
        self._ai_engine_factory = ai_engine_factory
        self._narratives: dict = {}  # _key() -> text
        self._saved: dict = {}  # _key() -> "saved ... · model" note
        self._profile_id: Optional[int] = None
        self._worker_profile: Optional[int] = None
        self._worker_model = ""
        self._worker: Optional[_NarrativeWorker] = None
        self._worker_key = None
        self._stream = ""
        self._chart: Optional[ChartData] = None
        self._name = ""
        self._individual = True
        self.report: Optional[yh.YearlyReport] = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(10)

        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("plannerGreeting")
        top.addWidget(self.title, 1)
        self.prev_btn = QPushButton("◀")
        self.next_btn = QPushButton("▶")
        self.year_spin = QSpinBox()
        self.year_spin.setRange(1800, 2400)
        self.year_spin.setValue(self._today().year)
        self.year_spin.setFixedWidth(90)
        self.year_spin.setToolTip("Calendar year")
        self.year_spin.valueChanged.connect(lambda _v: self.refresh())
        for b, step in ((self.prev_btn, -1), (self.next_btn, 1)):
            b.setFixedSize(36, 36)
            b.setStyleSheet("padding: 0; font-size: 14px;")
            b.clicked.connect(lambda _c, s=step: self.year_spin.setValue(
                self.year_spin.value() + s))
        self.prev_btn.setToolTip("Previous year")
        self.next_btn.setToolTip("Next year")
        top.addWidget(self.prev_btn)
        top.addWidget(self.year_spin)
        top.addWidget(self.next_btn)
        self.ai_btn = QPushButton("✦ AI Narrative")
        self.ai_btn.setToolTip(
            "Have the AI write this year's horoscope as prose, using only "
            "the computed report (provider and model from AI Settings)")
        self.ai_btn.clicked.connect(self.generate_narrative)
        top.addWidget(self.ai_btn)
        lay.addLayout(top)

        self.subtitle = QLabel()
        self.subtitle.setObjectName("plannerHeadline")
        self.subtitle.setWordWrap(True)
        self.subtitle.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.subtitle)

        strip = QHBoxLayout()
        strip.setSpacing(6)
        self.month_chips: List[QLabel] = []
        for _ in range(12):
            chip = QLabel()
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chip.setFixedSize(58, 44)
            strip.addWidget(chip)
            self.month_chips.append(chip)
        strip.addStretch(1)
        lay.addLayout(strip)

        legend = QLabel(
            f"<span style='color:{theme.GREEN}'>●</span> Good &nbsp; "
            f"<span style='color:{AMBER}'>●</span> Mixed &nbsp; "
            f"<span style='color:{theme.RED}'>●</span> Challenging "
            "&nbsp;— months rated by the transits of the Sun, Mars, "
            "Jupiter, Saturn and Rahu from the natal Moon")
        legend.setObjectName("plannerLegend")
        legend.setWordWrap(True)
        lay.addWidget(legend)

        self.detail = QTextBrowser()
        self.detail.setObjectName("plannerDetail")
        self.narrative = QTextBrowser()
        self.narrative.setObjectName("plannerDetail")
        self.views = QTabWidget()
        self.views.addTab(self.detail, "Report")
        self.views.addTab(self.narrative, "AI Narrative")
        lay.addWidget(self.views, 1)
        self.narrative_note = QLabel()
        self.narrative_note.setObjectName("plannerFooter")
        self.narrative_note.setWordWrap(True)
        lay.addWidget(self.narrative_note)
        self._render_empty()

    # ── public ──

    def set_person(self, name: str, chart: Optional[ChartData],
                   individual: bool = True,
                   profile_id: Optional[int] = None):
        """``profile_id``: the saved profile this chart belongs to, whose
        narratives are loaded and saved; None keeps them in memory."""
        self._name = name.strip()
        self._chart = chart
        self._individual = individual
        self._profile_id = profile_id
        self.refresh()

    def attach_profile(self, profile_id: Optional[int]):
        """The current chart was just saved as (or detached from) a
        profile: keep the narratives already written for it."""
        self._profile_id = profile_id
        if profile_id is not None and self._chart is not None:
            for key, text in list(self._narratives.items()):
                if key[0] == id(self._chart) and key not in self._saved:
                    self._store(profile_id, key[1], text, "")
                    self._saved[key] = self._saved_note(
                        narrative_store.get_narrative(
                            profile_id, narrative_store.YEARLY, key[1]))
        if self.report is not None:
            self._show_narrative()

    @property
    def year(self) -> int:
        return self.year_spin.value()

    def refresh(self):
        if self._chart is None:
            self._render_empty()
            return
        try:
            self.report = yh.yearly_report(self._chart, self.year)
        except Exception as e:
            self.report = None
            self._render_empty(f"Could not build the yearly horoscope: {e}")
            return
        self._render()

    # ── rendering ──

    def _whose(self) -> str:
        return f" for {escape(self._name)}" if self._name else ""

    def _render_empty(self, message: str = ""):
        self.title.setText(f"{self.year} Yearly Horoscope")
        self.subtitle.setText(
            escape(message) if message else
            "Calculate a chart, or pick a profile, to see the yearly "
            "horoscope.")
        for chip in self.month_chips:
            chip.setText("")
            chip.setStyleSheet("")
            chip.setToolTip("")
        self.detail.setHtml("")
        self.narrative.setHtml("")
        self.narrative_note.setText("")
        self.ai_btn.setEnabled(False)

    def _render(self):
        r = self.report
        assert r is not None
        self.title.setText(f"{r.year} Yearly Horoscope{self._whose()}")
        counts = {k: sum(1 for m in r.months if m.rating is k)
                  for k in yh.MonthRating}
        self.subtitle.setText(
            f"Moon sign <b>{r.moon_sign.full_name}</b> · Lagna "
            f"<b>{r.lagna_sign.full_name}</b> · "
            f"<span style='color:{theme.GREEN}'>"
            f"{counts[yh.MonthRating.GOOD]} good</span>, "
            f"<span style='color:{AMBER}'>"
            f"{counts[yh.MonthRating.MIXED]} mixed</span>, "
            f"<span style='color:{theme.RED}'>"
            f"{counts[yh.MonthRating.CHALLENGING]} challenging</span> months")
        for chip, m in zip(self.month_chips, r.months):
            chip.setText(m.name[:3])
            chip.setStyleSheet(
                f"background:{MONTH_COLOR[m.rating]}; color:#10131c; "
                "border-radius:10px; font-weight:600;")
            chip.setToolTip(self._month_tip(m))
        self.detail.setHtml(self._html(r))
        self._show_narrative()

    # ── AI narrative ──

    def _key(self):
        return (id(self._chart), self.year, self._name, self._individual)

    @property
    def busy(self) -> bool:
        return self._worker is not None

    @staticmethod
    def _saved_note(n) -> str:
        if n is None:
            return ""
        note = f"Saved with the profile {n.created_at[:16]} UTC"
        return note + (f" · {n.model}" if n.model else "")

    def _store(self, profile_id: int, year: int, text: str, model: str):
        try:
            narrative_store.save_narrative(
                profile_id, narrative_store.YEARLY, year, text, model)
        except Exception:
            pass  # a DB hiccup must not lose the on-screen narrative

    def _load_saved(self):
        """Pull the profile's saved narrative for this year into memory."""
        key = self._key()
        if self._profile_id is None or key in self._narratives:
            return
        try:
            n = narrative_store.get_narrative(
                self._profile_id, narrative_store.YEARLY, self.year)
        except Exception:
            n = None
        if n is not None:
            self._narratives[key] = n.text
            self._saved[key] = self._saved_note(n)

    def _show_narrative(self):
        """The narrative for this chart and year (memory or profile), or
        the hint."""
        self._load_saved()
        key = self._key()
        if self.busy and self._worker_key == key:
            self._render_stream()
            self.narrative_note.setText("")
        else:
            text = self._narratives.get(key)
            self.narrative.setHtml(md_document(text or NARRATIVE_HINT))
            if text is None:
                self.narrative_note.setText("")
            elif key in self._saved:
                self.narrative_note.setText(self._saved[key])
            else:
                self.narrative_note.setText(
                    "Not saved: save this chart as a profile on Birth Data "
                    "to keep its narratives.")
        self._update_ai_button()

    def _update_ai_button(self):
        ready = self.report is not None
        self.ai_btn.setEnabled(ready and not self.busy)
        self.ai_btn.setText("Writing…" if self.busy else
                            "✦ Regenerate" if self._key() in self._narratives
                            else "✦ AI Narrative")

    def generate_narrative(self):
        if self.report is None or self.busy or self._chart is None:
            return
        if self._ai_engine_factory is None:
            from jhora.ai.engine import AiConfig, AiEngine
            engine = AiEngine(AiConfig())
        else:
            engine = self._ai_engine_factory()
        subject = self._name or ("you" if self._individual else "the chart")
        self._worker_key = self._key()
        self._worker_profile = self._profile_id
        cfg = getattr(engine, "config", None)
        self._worker_model = (" ".join(
            x for x in (getattr(cfg, "provider", ""),
                        getattr(cfg, "model", "")) if x) if cfg else "")
        self._stream = ""
        self._worker = _NarrativeWorker(
            engine, self._chart, yh.report_facts(self.report), subject,
            self._individual)
        self._worker.token.connect(self._on_token)
        self._worker.done.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self.views.setCurrentWidget(self.narrative)
        self._render_stream()
        self._update_ai_button()
        self._worker.start()

    def _render_stream(self):
        body = self._stream or f"*Writing the {self._worker_key[1]} " \
                               "horoscope…*"
        self.narrative.setHtml(md_document(body))
        bar = self.narrative.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _on_token(self, text: str):
        self._stream += text
        if self._worker_key == self._key():
            self._render_stream()

    def _finish(self):
        if self._worker is not None:
            self._worker.wait(2000)
        self._worker = None
        self._show_narrative()

    def _on_done(self, text: str):
        final = (text or self._stream).strip()
        key = self._worker_key
        if final:
            self._narratives[key] = final
            self._saved.pop(key, None)
            if self._worker_profile is not None:
                self._store(self._worker_profile, key[1], final,
                            self._worker_model)
                try:
                    self._saved[key] = self._saved_note(
                        narrative_store.get_narrative(
                            self._worker_profile, narrative_store.YEARLY,
                            key[1]))
                except Exception:
                    pass
        self._finish()

    def _on_error(self, message: str):
        self._narratives.pop(self._worker_key, None)
        self._stream += f"\n\n**The AI could not write the narrative:** " \
                        f"{message}"
        key = self._worker_key
        self._finish()
        if key == self._key():
            self.narrative.setHtml(md_document(self._stream))

    @staticmethod
    def _planets(items) -> str:
        return ", ".join(f"{g.name.title()} ({h})" for g, h in items) or "—"

    def _month_tip(self, m: yh.MonthOutlook) -> str:
        return (f"{m.name}: {m.rating.value}\n"
                f"Favourable: {self._planets(m.good)}\n"
                f"Difficult: {self._planets(m.hard)}\n"
                f"Sun in house {m.sun_house}: {m.focus}")

    def _html(self, r: yh.YearlyReport) -> str:
        gold, dim = theme.GOLD, theme.DIM
        out = [f"<div style='font-size:14px'>"]
        out.append(f"<h3 style='color:{gold};margin:0'>Highlights</h3><ul>")
        out += [f"<li>{escape(h)}</li>" for h in r.highlights]
        out.append("</ul>")

        # Dasa
        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>"
                   "Dasa periods (Vimshottari)</h3>")
        out.append("<table cellpadding='4'><tr style='color:%s'>"
                   "<td>Period</td><td>Lord</td><td>From</td><td>To</td>"
                   "<td>Brings up (natal house; houses ruled)</td></tr>"
                   % dim)
        for d in r.dasas:
            where = (f"house {d.house}" if d.house else "")
            if d.rules:
                where += f"; rules {', '.join(map(str, d.rules))}"
            out.append(
                f"<tr><td>{d.level}</td><td><b>{d.lord}</b></td>"
                f"<td>{_d(d.start)}</td><td>{_d(d.end)}</td>"
                f"<td>{escape(d.themes)} <span style='color:{dim}'>"
                f"({where})</span></td></tr>")
        out.append("</table>")

        # Slow transits
        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>"
                   "Major transits</h3>")
        out.append("<table cellpadding='4'><tr style='color:%s'>"
                   "<td>Planet</td><td>Sign</td><td>Dates</td>"
                   "<td>From Moon</td><td>From Lagna</td><td>SAV</td>"
                   "<td>Area of life (from Lagna)</td></tr>" % dim)
        for g in yh.SLOW_PLANETS:
            for s in r.spells_for(g):
                ok = theme.GREEN if s.favourable else theme.RED
                verdict = "favourable" if s.favourable else "difficult"
                start = _d(s.start) if s.start_in_year else "before"
                end = _d(s.end) if s.end_in_year else "after"
                retro = " ℞" if s.retrograde and g not in (
                    Graha.RAHU, Graha.KETU) else ""
                sav = (f"<b>{s.sav}</b>" if s.strong_sign else str(s.sav))
                out.append(
                    f"<tr><td><b>{g.name.title()}</b>{retro}</td>"
                    f"<td>{s.sign.full_name}</td><td>{start} – {end}</td>"
                    f"<td><span style='color:{ok}'>{s.house_from_moon} "
                    f"({verdict})</span></td><td>{s.house_from_lagna}</td>"
                    f"<td>{sav}</td><td>"
                    f"{escape(yh.HOUSE_THEMES[s.house_from_lagna])}</td></tr>")
        out.append("</table>")
        out.append(
            f"<p style='color:{dim}'>Favourable houses from the Moon: "
            "Jupiter 2, 5, 7, 9, 11; Saturn, Rahu and Ketu 3, 6, 11. "
            f"SAV is the sign's Sarvashtakavarga score; {yh.SAV_STRONG}+ "
            "(bold) is strong and softens a difficult transit. "
            + " · ".join(f"{g.name.title()}: {n}"
                         for g, n in PLANET_NOTES.items()) + ".</p>")

        # Saturn
        if r.saturn_phases:
            out.append(f"<h3 style='color:{gold};margin-bottom:2px'>"
                       "Saturn from the Moon</h3><ul>")
            for p in r.saturn_phases:
                out.append(f"<li><b>{p.kind}</b>, Saturn {p.phase}: "
                           f"{_d(p.start)} – {_d(p.end)}</li>")
            out.append("</ul>")

        # Varshaphal
        if r.varshaphal:
            v = r.varshaphal
            grade_color = (theme.RED if v.muntha_grade == "challenging"
                           else theme.GREEN)
            out.append(
                f"<h3 style='color:{gold};margin-bottom:2px'>"
                "Varshaphal (Tajaka annual chart)</h3>"
                f"<p style='margin-top:2px'>Solar return (Varsha Pravesh): "
                f"<b>{v.pravesh_local:%d %b %Y, %H:%M}</b> local time; "
                f"{'the year of age' if self._individual else 'year'} "
                f"{v.age + 1} begins.<br>Muntha in "
                f"{v.muntha_sign.full_name}, house {v.muntha_house} from "
                f"the Lagna: <span style='color:{grade_color}'>"
                f"{v.muntha_grade}</span>; the year highlights "
                f"{escape(yh.HOUSE_THEMES[v.muntha_house])}.</p>")

        # Months
        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>"
                   "Month by month</h3>")
        out.append("<table cellpadding='4'><tr style='color:%s'>"
                   "<td>Month</td><td>Outlook</td><td>Supportive</td>"
                   "<td>Difficult</td><td>Focus (Sun from Moon)</td></tr>"
                   % dim)
        for m in r.months:
            c = MONTH_COLOR[m.rating]
            out.append(
                f"<tr><td>{m.name}</td><td style='color:{c}'>"
                f"<b>{m.rating.value}</b></td>"
                f"<td>{self._planets(m.good)}</td>"
                f"<td>{self._planets(m.hard)}</td>"
                f"<td>{escape(m.focus)}</td></tr>")
        out.append("</table>")
        out.append(
            f"<p style='color:{dim}'>Numbers in brackets are houses from "
            "the natal Moon. Month outlook = how many of the five are in a "
            "favourable house at mid-month (3+ good, 1–2 mixed, 0 "
            "challenging): a summary, not a classical rule.</p></div>")
        return "".join(out)
