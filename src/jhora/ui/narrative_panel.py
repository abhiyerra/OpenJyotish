"""AI narrative support shared by the Dashboard horoscope widgets.

A report widget mixes in :class:`NarrativeMixin`, calls
:meth:`_init_narrative` and :meth:`_build_narrative_views`, and provides
the hooks below. The mixin owns the "✦ AI Narrative" button, the
Report / AI Narrative views, streaming, the in-memory cache and saving
to the profile (``jhora.io.narratives``, one per profile, kind and
period).

Hooks a widget implements:

* ``NARRATIVE_KIND`` - ``narratives.YEARLY`` / ``narratives.MONTHLY``
* ``_period()`` - the stored period key for what is on screen
* ``_period_text(period)`` - "2027", "March 2027" (for messages)
* ``_narrative_request()`` - ``fn(engine, on_token) -> str`` for the
  current report, or None when there is no report
* ``report`` - the current report (None disables the button)
"""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QTabWidget, QTextBrowser

from jhora.io import narratives as narrative_store
from jhora.ui.richtext import md_document


class NarrativeWorker(QThread):
    token = pyqtSignal(str)
    done = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, fn: Callable, engine):
        super().__init__()
        self.fn, self.engine = fn, engine

    def run(self):
        try:
            self.done.emit(self.fn(self.engine, self.token.emit) or "")
        except Exception as e:
            self.error.emit(str(e))


class NarrativeMixin:
    NARRATIVE_KIND = ""
    # Provided by the host widget.
    report = None
    _chart = None
    _name = ""
    _individual = True
    NOT_SAVED = ("Not saved: save this chart as a profile on the Birth page to "
                 "keep its narratives.")

    # ── setup ──

    def _init_narrative(self, ai_engine_factory: Optional[Callable]):
        self._ai_engine_factory = ai_engine_factory
        self._narratives: dict = {}  # _narrative_key() -> text
        self._saved: dict = {}  # _narrative_key() -> "saved ..." note
        self._profile_id: Optional[int] = None
        self._worker: Optional[NarrativeWorker] = None
        self._worker_key = None
        self._worker_profile: Optional[int] = None
        self._worker_model = ""
        self._stream = ""

    def _make_ai_button(self, tooltip: str) -> QPushButton:
        self.ai_btn = QPushButton("✦ AI Narrative")
        self.ai_btn.setToolTip(tooltip)
        self.ai_btn.clicked.connect(self.generate_narrative)
        return self.ai_btn

    def _build_narrative_views(self, lay, detail_object_name: str):
        self.detail = QTextBrowser()
        self.detail.setObjectName(detail_object_name)
        self.narrative = QTextBrowser()
        self.narrative.setObjectName(detail_object_name)
        self.views = QTabWidget()
        self.views.addTab(self.detail, "Report")
        self.views.addTab(self.narrative, "AI Narrative")
        lay.addWidget(self.views, 1)
        self.narrative_note = QLabel()
        self.narrative_note.setObjectName("plannerFooter")
        self.narrative_note.setWordWrap(True)
        lay.addWidget(self.narrative_note)

    def _clear_narrative_views(self):
        self.detail.setHtml("")
        self.narrative.setHtml("")
        self.narrative_note.setText("")
        self.ai_btn.setEnabled(False)

    # ── hooks (override) ──

    def _period(self) -> int:
        raise NotImplementedError

    def _period_text(self, period: int) -> str:
        return str(period)

    def _narrative_request(self):
        raise NotImplementedError

    def _writing_text(self, period: int) -> str:
        return f"Writing the {self._period_text(period)} horoscope…"

    def _narrative_hint(self) -> str:
        return ("Click ✦ AI Narrative to have the AI write this report as "
                "a readable story. It uses only the computed report, with "
                "the provider and model from Settings → AI.")

    # ── public ──

    @property
    def busy(self) -> bool:
        return self._worker is not None

    def attach_profile(self, profile_id: Optional[int]):
        """The current chart was just saved as (or detached from) a
        profile: keep the narratives already written for it."""
        self._profile_id = profile_id
        if profile_id is not None and self._chart is not None:
            for key, text in list(self._narratives.items()):
                if key[0] == id(self._chart) and key not in self._saved:
                    self._store(profile_id, key[1], text, "")
                    self._saved[key] = self._saved_note(self._fetch(
                        profile_id, key[1]))
        if self.report is not None:
            self._show_narrative()

    def generate_narrative(self):
        request = self._narrative_request() if self.report is not None \
            else None
        if request is None or self.busy or self._chart is None:
            return
        if self._ai_engine_factory is None:
            from jhora.ai.engine import AiConfig, AiEngine
            engine = AiEngine(AiConfig())
        else:
            engine = self._ai_engine_factory()
        self._worker_key = self._narrative_key()
        self._worker_profile = self._profile_id
        cfg = getattr(engine, "config", None)
        self._worker_model = (" ".join(
            x for x in (getattr(cfg, "provider", ""),
                        getattr(cfg, "model", "")) if x) if cfg else "")
        self._stream = ""
        self._worker = NarrativeWorker(request, engine)
        self._worker.token.connect(self._on_token)
        self._worker.done.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self.views.setCurrentWidget(self.narrative)
        self._render_stream()
        self._update_ai_button()
        self._worker.start()

    # ── internals ──

    def _narrative_key(self):
        return (id(self._chart), self._period(), self._name,
                self._individual)

    @staticmethod
    def _saved_note(n) -> str:
        if n is None:
            return ""
        note = f"Saved with the profile {n.created_at[:16]} UTC"
        return note + (f" · {n.model}" if n.model else "")

    def _fetch(self, profile_id: int, period: int):
        try:
            return narrative_store.get_narrative(
                profile_id, self.NARRATIVE_KIND, period)
        except Exception:
            return None

    def _store(self, profile_id: int, period: int, text: str, model: str):
        try:
            narrative_store.save_narrative(
                profile_id, self.NARRATIVE_KIND, period, text, model)
        except Exception:
            pass  # a DB hiccup must not lose the on-screen narrative

    def _load_saved(self):
        key = self._narrative_key()
        if self._profile_id is None or key in self._narratives:
            return
        n = self._fetch(self._profile_id, key[1])
        if n is not None:
            self._narratives[key] = n.text
            self._saved[key] = self._saved_note(n)

    def _show_narrative(self):
        """The narrative for this chart and period (memory or profile),
        or the hint."""
        self._load_saved()
        key = self._narrative_key()
        if self.busy and self._worker_key == key:
            self._render_stream()
            self.narrative_note.setText("")
        else:
            text = self._narratives.get(key)
            self.narrative.setHtml(md_document(text or
                                               self._narrative_hint()))
            if text is None:
                self.narrative_note.setText("")
            elif key in self._saved:
                self.narrative_note.setText(self._saved[key])
            else:
                self.narrative_note.setText(self.NOT_SAVED)
        self._update_ai_button()

    def _update_ai_button(self):
        ready = self.report is not None
        self.ai_btn.setEnabled(ready and not self.busy)
        self.ai_btn.setText(
            "Writing…" if self.busy else
            "✦ Regenerate" if self._narrative_key() in self._narratives
            else "✦ AI Narrative")

    def _render_stream(self):
        body = self._stream or f"*{self._writing_text(self._worker_key[1])}*"
        self.narrative.setHtml(md_document(body))
        bar = self.narrative.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _on_token(self, text: str):
        self._stream += text
        if self._worker_key == self._narrative_key():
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
                n = self._fetch(self._worker_profile, key[1])
                if n is not None:
                    self._saved[key] = self._saved_note(n)
        self._finish()

    def _on_error(self, message: str):
        self._narratives.pop(self._worker_key, None)
        self._stream += ("\n\n**The AI could not write the narrative:** "
                         f"{message}")
        key = self._worker_key
        self._finish()
        if key == self._narrative_key():
            self.narrative.setHtml(md_document(self._stream))
