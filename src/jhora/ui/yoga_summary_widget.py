"""Chart & Varga → Yogas: AI summary of the yoga clicked in the table.

Clicking a row calls :meth:`YogaSummaryPanel.show_yoga`, which streams a
short AI summary built only from ``yogas.report_facts`` (the yoga and the
placements of its planets). Summaries are cached per chart and yoga, so
clicking back is instant; a summary still being written keeps running
when another yoga is clicked and is shown when you return to it.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QTextBrowser,
                             QVBoxLayout, QWidget)

from jhora.calc import yogas as yg
from jhora.charts.chart import ChartData
from jhora.ui.narrative_panel import NarrativeWorker
from jhora.ui.richtext import md_document

HINT = ("Click a yoga above for an AI summary of it in this chart. It uses "
        "only the detected yoga and its planets' placements, with the "
        "provider and model from Settings → AI.")


def yoga_key(y: yg.YogaResult) -> Tuple:
    return (y.name, y.category, tuple(g.name for g in y.planets))


class YogaSummaryPanel(QWidget):
    def __init__(self, parent=None,
                 ai_engine_factory: Optional[Callable] = None):
        super().__init__(parent)
        self._ai_engine_factory = ai_engine_factory
        self._chart: Optional[ChartData] = None
        self._name = ""
        self._individual = True
        self.yoga: Optional[yg.YogaResult] = None
        self._texts: Dict[Tuple, str] = {}  # (chart id, yoga key) -> text
        self._streams: Dict[Tuple, str] = {}
        self._workers: Dict[Tuple, NarrativeWorker] = {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(4)
        top = QHBoxLayout()
        self.title = QLabel("✦ AI summary")
        self.title.setObjectName("plannerHeadline")
        top.addWidget(self.title, 1)
        self.regen_btn = QPushButton("✦ Regenerate")
        self.regen_btn.setToolTip("Write this yoga's summary again")
        self.regen_btn.clicked.connect(self.regenerate)
        top.addWidget(self.regen_btn)
        lay.addLayout(top)
        self.text = QTextBrowser()
        self.text.setObjectName("plannerDetail")
        lay.addWidget(self.text, 1)
        self._render()

    # ── public ──

    def set_chart(self, chart: Optional[ChartData], name: str = "",
                  individual: bool = True):
        self._chart = chart
        self._name = name.strip()
        self._individual = individual
        self.yoga = None
        self._render()

    @property
    def busy(self) -> bool:
        return bool(self._workers)

    def show_yoga(self, y: Optional[yg.YogaResult]):
        """Show the summary for ``y``, writing it if there is none yet."""
        self.yoga = y
        if y is not None and self._chart is not None \
                and self._key() not in self._texts \
                and self._key() not in self._workers:
            self._start()
        self._render()

    def regenerate(self):
        if self.yoga is None or self._key() in self._workers:
            return
        self._texts.pop(self._key(), None)
        self._start()
        self._render()

    # ── internals ──

    def _key(self, y: Optional[yg.YogaResult] = None) -> Tuple:
        return (id(self._chart), yoga_key(y or self.yoga))

    def _start(self):
        key, chart, y = self._key(), self._chart, self.yoga
        assert chart is not None and y is not None
        facts = yg.report_facts(chart, y)
        subject = self._name or ("you" if self._individual else "the chart")
        individual = self._individual
        if self._ai_engine_factory is None:
            from jhora.ai.engine import AiConfig, AiEngine
            engine = AiEngine(AiConfig())
        else:
            engine = self._ai_engine_factory()

        def request(eng, on_token):
            return eng.yoga_narrative(chart, facts, subject, individual,
                                      on_token=on_token)

        worker = NarrativeWorker(request, engine)
        self._streams[key] = ""
        worker.token.connect(lambda t, k=key: self._on_token(k, t))
        worker.done.connect(lambda t, k=key: self._on_done(k, t))
        worker.error.connect(lambda m, k=key: self._on_error(k, m))
        self._workers[key] = worker
        worker.start()

    def _on_token(self, key, text: str):
        self._streams[key] = self._streams.get(key, "") + text
        if self.yoga is not None and key == self._key():
            self._render()

    def _finish(self, key):
        worker = self._workers.pop(key, None)
        if worker is not None:
            worker.wait(2000)
        self._streams.pop(key, None)
        if self.yoga is not None and key == self._key():
            self._render()

    def _on_done(self, key, text: str):
        final = (text or self._streams.get(key, "")).strip()
        if final:
            self._texts[key] = final
        self._finish(key)

    def _on_error(self, key, message: str):
        self._texts[key] = (self._streams.get(key, "") +
                            "\n\n**The AI could not write the summary:** "
                            f"{message}").strip()
        self._finish(key)

    def _render(self):
        y = self.yoga
        if y is None or self._chart is None:
            self.title.setText("✦ AI summary")
            self.text.setHtml(md_document(HINT))
            self.regen_btn.setEnabled(False)
            return
        key = self._key()
        self.title.setText(f"✦ AI summary · {y.name}")
        writing = key in self._workers
        if writing:
            body = self._streams.get(key) or f"*Writing about {y.name}…*"
        else:
            body = self._texts.get(key, "")
        self.text.setHtml(md_document(body))
        if writing:
            bar = self.text.verticalScrollBar()
            bar.setValue(bar.maximum())
        self.regen_btn.setEnabled(not writing and key in self._texts)
