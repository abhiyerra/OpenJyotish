"""A panel under a table that writes a short AI summary of the clicked row.

:class:`AiSummaryPanel` holds everything the Yogas and Varga summaries
share. Clicking a row calls :meth:`show_item`, which streams a summary built
only from the engine's facts for that item. Summaries are cached per
chart and item, so clicking back is instant, and saved with the profile
(under the subclass's narrative ``KIND``) when the chart is a saved
profile. A summary still being written keeps running when another row is
clicked and is shown when you return to it.

Subclasses set ``KIND``, ``HINT`` and ``WHAT`` and implement
:meth:`item_key`, :meth:`item_period`, :meth:`item_title`,
:meth:`item_facts` and :meth:`request`.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Hashable, Optional, Tuple

from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QTextBrowser,
                             QVBoxLayout, QWidget)

from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.ui.narrative_panel import NarrativeWorker
from jhora.ui.richtext import md_document


def saved_note(n) -> str:
    if n is None:
        return ""
    note = f"Saved with the profile {n.created_at[:16]} UTC"
    return note + (f" · {n.model}" if n.model else "")


class AiSummaryPanel(QWidget):
    #: profile_narratives kind the summaries are saved under.
    KIND = ""
    #: Shown before any row is clicked.
    HINT = ""
    #: What the summaries are about, for the "Not saved" note.
    WHAT = "summaries"

    def __init__(self, parent=None,
                 ai_engine_factory: Optional[Callable] = None):
        super().__init__(parent)
        self._ai_engine_factory = ai_engine_factory
        self._chart: Optional[ChartData] = None
        self._name = ""
        self._individual = True
        self._profile_id: Optional[int] = None
        self.item: Any = None
        self._texts: Dict[Tuple, str] = {}  # (chart id, item key) -> text
        self._notes: Dict[Tuple, str] = {}  # key -> "Saved with ..." note
        self._items: Dict[Tuple, Any] = {}  # key -> item
        self._streams: Dict[Tuple, str] = {}
        self._workers: Dict[Tuple, NarrativeWorker] = {}
        self._save_to: Dict[Tuple, Tuple] = {}  # key -> (profile, period, model)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(4)
        top = QHBoxLayout()
        self.title = QLabel("✦ AI summary")
        self.title.setObjectName("plannerHeadline")
        top.addWidget(self.title, 1)
        self.regen_btn = QPushButton("✦ Regenerate")
        self.regen_btn.setToolTip("Write this summary again")
        self.regen_btn.clicked.connect(self.regenerate)
        top.addWidget(self.regen_btn)
        lay.addLayout(top)
        self.text = QTextBrowser()
        self.text.setObjectName("plannerDetail")
        lay.addWidget(self.text, 1)
        self.note = QLabel()
        self.note.setObjectName("plannerFooter")
        self.note.setWordWrap(True)
        lay.addWidget(self.note)
        self._render()

    # ── subclass hooks ──

    def item_key(self, item) -> Hashable:
        raise NotImplementedError

    def item_period(self, item) -> int:
        raise NotImplementedError

    def item_title(self, item) -> str:
        raise NotImplementedError

    def item_facts(self, chart: ChartData, item) -> str:
        raise NotImplementedError

    def request(self, eng, chart: ChartData, facts: str, subject: str,
                individual: bool, on_token) -> str:
        raise NotImplementedError

    @property
    def not_saved(self) -> str:
        return (f"Not saved: save this chart as a profile on the Birth page "
                f"to keep its {self.WHAT}.")

    # ── public ──

    def set_chart(self, chart: Optional[ChartData], name: str = "",
                  individual: bool = True,
                  profile_id: Optional[int] = None):
        self._chart = chart
        self._name = name.strip()
        self._individual = individual
        self._profile_id = profile_id
        self.item = None
        self._render()

    def attach_profile(self, profile_id: Optional[int]):
        """The chart was just saved as (or detached from) a profile:
        save the summaries already written for it."""
        self._profile_id = profile_id
        if profile_id is not None and self._chart is not None:
            for key, text in list(self._texts.items()):
                if key[0] == id(self._chart) and key not in self._notes \
                        and key in self._items:
                    period = self.item_period(self._items[key])
                    self._store(profile_id, period, text, "")
                    self._notes[key] = saved_note(
                        self._fetch(profile_id, period))
        self._render()

    @property
    def busy(self) -> bool:
        return bool(self._workers)

    def show_item(self, item):
        """Show the summary for ``item``, writing it if there is none yet."""
        self.item = item
        if item is not None and self._chart is not None:
            self._items[self._key()] = item
            self._load_saved()
            if self._key() not in self._texts \
                    and self._key() not in self._workers:
                self._start()
        self._render()

    def regenerate(self):
        if self.item is None or self._key() in self._workers:
            return
        self._texts.pop(self._key(), None)
        self._notes.pop(self._key(), None)
        self._start()
        self._render()

    # ── internals ──

    def _key(self, item=None) -> Tuple:
        return (id(self._chart), self.item_key(
            item if item is not None else self.item))

    def _fetch(self, profile_id: int, period: int):
        try:
            return narrative_store.get_narrative(profile_id, self.KIND,
                                                 period)
        except Exception:
            return None

    def _store(self, profile_id: int, period: int, text: str, model: str):
        try:
            narrative_store.save_narrative(profile_id, self.KIND, period,
                                           text, model)
        except Exception:
            pass  # a DB hiccup must not lose the on-screen summary

    def _load_saved(self):
        key = self._key()
        if self._profile_id is None or key in self._texts:
            return
        n = self._fetch(self._profile_id, self.item_period(self.item))
        if n is not None:
            self._texts[key] = n.text
            self._notes[key] = saved_note(n)

    def _start(self):
        key, chart, item = self._key(), self._chart, self.item
        assert chart is not None and item is not None
        profile_id = self._profile_id
        facts = self.item_facts(chart, item)
        subject = self._name or ("you" if self._individual else "the chart")
        individual = self._individual
        if self._ai_engine_factory is None:
            from jhora.ai.engine import AiConfig, AiEngine
            engine = AiEngine(AiConfig())
        else:
            engine = self._ai_engine_factory()
        cfg = getattr(engine, "config", None)
        model = " ".join(x for x in (getattr(cfg, "provider", ""),
                                     getattr(cfg, "model", "")) if x)
        self._save_to[key] = (profile_id, self.item_period(item), model)

        def request(eng, on_token):
            return self.request(eng, chart, facts, subject, individual,
                                on_token)

        worker = NarrativeWorker(request, engine)
        self._streams[key] = ""
        worker.token.connect(lambda t, k=key: self._on_token(k, t))
        worker.done.connect(lambda t, k=key: self._on_done(k, t))
        worker.error.connect(lambda m, k=key: self._on_error(k, m))
        self._workers[key] = worker
        worker.start()

    def _on_token(self, key, text: str):
        self._streams[key] = self._streams.get(key, "") + text
        if self.item is not None and key == self._key():
            self._render()

    def _finish(self, key):
        worker = self._workers.pop(key, None)
        if worker is not None:
            worker.wait(2000)
        self._streams.pop(key, None)
        if self.item is not None and key == self._key():
            self._render()

    def _on_done(self, key, text: str):
        final = (text or self._streams.get(key, "")).strip()
        profile_id, period, model = self._save_to.pop(key, (None, 0, ""))
        if final:
            self._texts[key] = final
            self._notes.pop(key, None)
            if profile_id is not None:
                self._store(profile_id, period, final, model)
                n = self._fetch(profile_id, period)
                if n is not None:
                    self._notes[key] = saved_note(n)
        self._finish(key)

    def _on_error(self, key, message: str):
        self._save_to.pop(key, None)
        self._notes.pop(key, None)
        self._texts[key] = (self._streams.get(key, "") +
                            "\n\n**The AI could not write the summary:** "
                            f"{message}").strip()
        self._finish(key)

    def _render(self):
        item = self.item
        if item is None or self._chart is None:
            self.title.setText("✦ AI summary")
            self.text.setHtml(md_document(self.HINT))
            self.regen_btn.setEnabled(False)
            self.note.setText("")
            return
        key = self._key()
        title = self.item_title(item)
        self.title.setText(f"✦ AI summary · {title}")
        writing = key in self._workers
        if writing:
            body = self._streams.get(key) or f"*Writing about {title}…*"
        else:
            body = self._texts.get(key, "")
        self.text.setHtml(md_document(body))
        if writing:
            bar = self.text.verticalScrollBar()
            bar.setValue(bar.maximum())
        self.regen_btn.setEnabled(not writing and key in self._texts)
        if writing or key not in self._texts:
            self.note.setText("")
        else:
            self.note.setText(self._notes.get(key) or
                              ("" if key in self._notes else self.not_saved))
