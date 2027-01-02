"""Birth → Nakshatras: the birth (Janma) nakshatra and an AI report on it
with Current Nakshatra, Your Strengths, Your Weaknesses and Your Shakti.

The table comes from ``nakshatra_reading.summary``; ✦ AI Report writes the
report from ``nakshatra_reading.report_facts`` only. It is saved with the
profile (``narratives.NAKSHATRA``) and reloads without an AI call.
"""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSplitter,
                             QTextBrowser, QVBoxLayout, QWidget)

from jhora.calc import nakshatra_reading as nr
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.ui.ai_summary_panel import AiSummaryPanel
from jhora.ui.richtext import md_document

EMPTY = "Calculate a chart or pick a profile to see its birth nakshatra."
REPORT_PERIOD = 1


class NakshatraReportPanel(AiSummaryPanel):
    """A single item per chart: the Janma nakshatra report."""
    KIND = narrative_store.NAKSHATRA
    HINT = ("Click ✦ AI Report above for a report on this nakshatra: "
            "Current Nakshatra, Your Strengths, Your Weaknesses and Your "
            "Shakti. It uses only the computed nakshatra facts, with the "
            "provider and model from Settings → AI.")
    WHAT = "nakshatra report"

    def item_key(self, item):
        return ("janma", item)

    def item_period(self, item) -> int:
        return REPORT_PERIOD

    def item_title(self, item) -> str:
        return f"{item} report"

    def item_facts(self, chart, item) -> str:
        return nr.report_facts(chart)

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.nakshatra_narrative(chart, facts, subject, individual,
                                       on_token=on_token)

    def has_saved(self) -> bool:
        return (self._profile_id is not None and self._fetch(
            self._profile_id, REPORT_PERIOD) is not None)


class NakshatraWidget(QWidget):
    def __init__(self, parent=None,
                 ai_engine_factory: Optional[Callable] = None):
        super().__init__(parent)
        self._chart: Optional[ChartData] = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        top = QHBoxLayout()
        self.title = QLabel("Birth nakshatra")
        self.title.setObjectName("plannerHeadline")
        top.addWidget(self.title, 1)
        self.ai_btn = QPushButton("✦ AI Report")
        self.ai_btn.setToolTip("Write an AI report on the birth nakshatra")
        self.ai_btn.clicked.connect(self.write_report)
        top.addWidget(self.ai_btn)
        lay.addLayout(top)
        self.facts = QTextBrowser()
        self.facts.setObjectName("plannerDetail")
        self.panel = NakshatraReportPanel(ai_engine_factory=ai_engine_factory)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.facts)
        split.addWidget(self.panel)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 3)
        split.setChildrenCollapsible(False)
        lay.addWidget(split, 1)
        self._render()

    def set_person(self, name: str, chart: Optional[ChartData],
                   individual: bool = True,
                   profile_id: Optional[int] = None):
        self._chart = chart
        who = name.strip()
        self.title.setText("Birth nakshatra" + (f" for {who}" if who else ""))
        self.panel.set_chart(chart, name, individual, profile_id=profile_id)
        if chart is not None and self.panel.has_saved():
            self.panel.show_item(nr.nakshatra_name(chart))
        self._render()

    def attach_profile(self, profile_id: Optional[int]):
        self.panel.attach_profile(profile_id)

    def write_report(self):
        if self._chart is not None:
            self.panel.show_item(nr.nakshatra_name(self._chart))

    def _render(self):
        cd = self._chart
        self.ai_btn.setEnabled(cd is not None)
        if cd is None:
            self.facts.setHtml(md_document(EMPTY))
            return
        rows = ["| Janma nakshatra | |", "|---|---|"] + [
            f"| **{k}** | {v} |" for k, v in nr.summary(cd).items()]
        self.facts.setHtml(md_document("\n".join(rows)))
