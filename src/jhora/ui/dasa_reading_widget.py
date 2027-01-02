"""Dasas → Reading: the running Mahadasha, Antardasha and Pratyantardasha,
and an AI reading of them with 3 things to do and 3 to avoid.

The facts come from ``dasa_reading``; the AI reading (``✦ AI Reading``)
is built only from ``dasa_reading.report_facts``. It is saved with the
profile (``narratives.DASA``) per Mahadasha / Antardasha, so it reloads
without an AI call until the Antardasha changes.
"""

from __future__ import annotations

from datetime import date
from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSplitter,
                             QTextBrowser, QVBoxLayout, QWidget)

from jhora.calc import dasa_reading as dr
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.ui.ai_summary_panel import AiSummaryPanel
from jhora.ui.richtext import md_document

EMPTY = "Calculate a chart or pick a profile to see its running dasas."


def dasa_key(cur: dr.CurrentDasas):
    return (cur.mahadasha.lord.upper(), cur.antardasha.lord.upper(),
            f"{cur.antardasha.start:%Y-%m-%d}")


class DasaReadingPanel(AiSummaryPanel):
    """Items are :class:`dasa_reading.CurrentDasas`."""
    KIND = narrative_store.DASA
    HINT = ("Click ✦ AI Reading above for a reading of these periods, with "
            "3 things to do and 3 to avoid. It uses only the computed dasas "
            "and their lords' placements, with the provider and model from "
            "Settings → AI.")
    WHAT = "dasa readings"

    def item_key(self, item):
        return dasa_key(item)

    def item_period(self, item) -> int:
        return narrative_store.dasa_period(*dasa_key(item))

    def item_title(self, item) -> str:
        return (f"{item.mahadasha.lord.title()} / "
                f"{item.antardasha.lord.title()}")

    def item_facts(self, chart, item) -> str:
        return dr.report_facts(chart, item)

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.dasa_narrative(chart, facts, subject, individual,
                                  on_token=on_token)

    def has_saved(self, item) -> bool:
        return (self._profile_id is not None and self._fetch(
            self._profile_id, self.item_period(item)) is not None)


class DasaReadingWidget(QWidget):
    def __init__(self, parent=None,
                 ai_engine_factory: Optional[Callable] = None,
                 today: Optional[Callable[[], date]] = None):
        super().__init__(parent)
        self._today = today or date.today
        self._chart: Optional[ChartData] = None
        self.current: Optional[dr.CurrentDasas] = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        top_row = QHBoxLayout()
        self.title = QLabel("Current dasas")
        self.title.setObjectName("plannerHeadline")
        top_row.addWidget(self.title, 1)
        self.ai_btn = QPushButton("✦ AI Reading")
        self.ai_btn.setToolTip("Write an AI reading of the running periods")
        self.ai_btn.clicked.connect(self.write_reading)
        top_row.addWidget(self.ai_btn)
        lay.addLayout(top_row)

        self.facts = QTextBrowser()
        self.facts.setObjectName("plannerDetail")
        self.panel = DasaReadingPanel(ai_engine_factory=ai_engine_factory)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.facts)
        split.addWidget(self.panel)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 3)
        split.setChildrenCollapsible(False)
        lay.addWidget(split, 1)
        self._render()

    # ── public ──

    def set_person(self, name: str, chart: Optional[ChartData],
                   individual: bool = True,
                   profile_id: Optional[int] = None):
        self._chart = chart
        self.current = (dr.current_dasas(chart, self._today())
                        if chart is not None else None)
        who = name.strip()
        self.title.setText("Current dasas" + (f" for {who}" if who else ""))
        self.panel.set_chart(chart, name, individual, profile_id=profile_id)
        # A reading saved for these periods shows without an AI call.
        if self.current is not None and self.panel.has_saved(self.current):
            self.panel.show_item(self.current)
        self._render()

    def attach_profile(self, profile_id: Optional[int]):
        self.panel.attach_profile(profile_id)

    def write_reading(self):
        if self.current is not None:
            self.panel.show_item(self.current)

    # ── internals ──

    def _render(self):
        cur = self.current
        self.ai_btn.setEnabled(cur is not None)
        if cur is None:
            self.facts.setHtml(md_document(EMPTY))
            return
        rows = ["| Period | Lord | From | To | In the birth chart |",
                "|---|---|---|---|---|"]
        periods = [cur.mahadasha, cur.antardasha]
        if cur.pratyantardasha is not None:
            periods.append(cur.pratyantardasha)
        for s in periods:
            where = f"house {s.house}" if s.house else ""
            if s.rules:
                where += (", " if where else "") + "rules " + ", ".join(
                    map(str, s.rules))
            rows.append(f"| {s.level} | **{s.lord.title()}** | "
                        f"{s.start:%Y-%m-%d} | {s.end:%Y-%m-%d} | {where} |")
        text = "\n".join(rows)
        if cur.next_antardashas:
            text += "\n\n**Next Antardashas:** " + ", ".join(
                f"{s.lord.title()} ({s.start:%b %Y})"
                for s in cur.next_antardashas)
        self.facts.setHtml(md_document(text))
