"""Dashboard → TL;DR: the next 30 days in brief, with an AI list of three
things to focus on and three to avoid.

The facts come from ``tldr.report_facts``; ✦ TL;DR writes the lists from
those facts only. Saved with the profile (``narratives.TLDR``) per start
day, so it reloads without an AI call for the rest of that day.
"""

from __future__ import annotations

from datetime import date
from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSplitter,
                             QTextBrowser, QVBoxLayout, QWidget)

from jhora.calc import tldr
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.ui.ai_summary_panel import AiSummaryPanel
from jhora.ui.richtext import md_document

EMPTY = "Calculate a chart or pick a profile to see the next 30 days."


class TldrPanel(AiSummaryPanel):
    """Items are the window's start date."""
    KIND = narrative_store.TLDR
    HINT = ("Click ✦ TL;DR above for three things to focus on and three to "
            "avoid in the next 30 days. It uses only the computed dasas, "
            "transits and day ratings, with the provider and model from "
            "Settings → AI.")
    WHAT = "TL;DRs"

    def item_key(self, item):
        return ("tldr", item.isoformat())

    def item_period(self, item) -> int:
        return narrative_store.day_period(item.year, item.month, item.day)

    def item_title(self, item) -> str:
        return f"next 30 days from {item:%d %b %Y}"

    def item_facts(self, chart, item) -> str:
        return tldr.report_facts(chart, item)

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.tldr_narrative(chart, facts, subject, individual,
                                  on_token=on_token)

    def has_saved(self, item) -> bool:
        return (self._profile_id is not None and self._fetch(
            self._profile_id, self.item_period(item)) is not None)


class TldrWidget(QWidget):
    def __init__(self, parent=None,
                 ai_engine_factory: Optional[Callable] = None,
                 today: Optional[Callable[[], date]] = None):
        super().__init__(parent)
        self._today = today or date.today
        self._chart: Optional[ChartData] = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        top = QHBoxLayout()
        self.title = QLabel("Next 30 days")
        self.title.setObjectName("plannerHeadline")
        top.addWidget(self.title, 1)
        self.ai_btn = QPushButton("✦ TL;DR")
        self.ai_btn.setToolTip("Three things to focus on and three to avoid "
                               "in the next 30 days")
        self.ai_btn.clicked.connect(self.write)
        top.addWidget(self.ai_btn)
        lay.addLayout(top)
        self.panel = TldrPanel(ai_engine_factory=ai_engine_factory)
        self.facts = QTextBrowser()
        self.facts.setObjectName("plannerDetail")
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.panel)  # the TL;DR first: it is the point
        split.addWidget(self.facts)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        split.setChildrenCollapsible(False)
        lay.addWidget(split, 1)
        self._render()

    def set_person(self, name: str, chart: Optional[ChartData],
                   individual: bool = True,
                   profile_id: Optional[int] = None):
        self._chart = chart
        who = name.strip()
        self.title.setText("Next 30 days" + (f" for {who}" if who else ""))
        self.panel.set_chart(chart, name, individual, profile_id=profile_id)
        if chart is not None and self.panel.has_saved(self._today()):
            self.panel.show_item(self._today())
        self._render()

    def attach_profile(self, profile_id: Optional[int]):
        self.panel.attach_profile(profile_id)

    def write(self):
        if self._chart is not None:
            self.panel.show_item(self._today())

    def _render(self):
        cd = self._chart
        self.ai_btn.setEnabled(cd is not None)
        if cd is None:
            self.facts.setHtml(md_document(EMPTY))
            return
        out = []
        for line in tldr.report_facts(cd, self._today()).splitlines():
            if not line.strip():
                out.append("")
            elif line.startswith("- "):
                out.append(line)
            elif line.isupper() or line.endswith(":") or ":" in line[:40] \
                    and line.split(":")[0].isupper():
                out.append(f"**{line}**")
            else:
                out.append(line + "  ")
        self.facts.setHtml(md_document("\n".join(out)))
