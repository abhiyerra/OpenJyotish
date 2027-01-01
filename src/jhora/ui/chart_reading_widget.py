"""Chart Reading page: profile picker, nine topic cards, topic detail."""

from __future__ import annotations

from html import escape
from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
                             QPushButton, QScrollArea, QStackedWidget,
                             QVBoxLayout, QWidget)

_CLEAR_SCROLL = ("QScrollArea { background: transparent; border: none; }"
                 "QScrollArea > QWidget > QWidget { background: transparent; }")

from jhora.calc import chart_reading as cr
from jhora.calc import yearly_horoscope as yh
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.types.graha import Graha
from jhora.ui import glyphs, theme
from jhora.ui.fonts import ui_font
from jhora.ui.narrative_panel import NarrativeMixin

#: Card accent per topic (muted so text stays readable on the dark theme).
TOPIC_COLORS: Dict[str, str] = {
    "personality": "#c9a13b", "essence": "#7c7fd6", "persona": "#d9843a",
    "karmic": "#3c9f84", "bravery": "#c9604a", "speech": "#3c97a8",
    "harmony": "#b8639f", "prosperity": "#86a544", "limits": "#5a6cbd",
}

DIGNITY_LABEL = {"exalted": "Exalted", "moolatrikona": "Moolatrikona",
                 "own": "Own sign", "friend": "Friend's sign",
                 "neutral": "Neutral", "enemy": "Enemy's sign",
                 "debilitated": "Debilitated", "node": "Node"}


def _glyph(t: cr.Topic, cd: ChartData):
    """(text, family) for the card's symbol: sign for the Lagna, else the
    first body's planet glyph ("" family = plain-text abbreviation)."""
    body = t.bodies[0]
    if body is None:
        text, family, _ = glyphs.glyph_for_rasi(cd.lagna.rasi)
    else:
        text, family, _ = glyphs.glyph_for_graha(body)
    return text, family


class ReadingCard(QFrame):
    """A clickable topic card: title, placements, symbol."""

    clicked = pyqtSignal(str)

    def __init__(self, t: cr.Topic, parent=None):
        super().__init__(parent)
        self.topic = t
        self.setObjectName("readingCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(132)
        color = TOPIC_COLORS[t.key]
        c = QColor(color)
        tint = f"rgba({c.red()}, {c.green()}, {c.blue()}, 90)"
        self.setStyleSheet(
            f"QFrame#readingCard {{ border-radius: 14px; border: 1px solid "
            f"{color}; background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {tint}, stop:1 {theme.BG_PANEL}); }}"
            f"QFrame#readingCard:hover {{ border: 2px solid {color}; }}"
            "QLabel { background: transparent; border: none; }")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 14, 14, 14)
        text_col = QVBoxLayout()
        self.title = QLabel(t.title)
        self.title.setFont(ui_font(15, QFont.Weight.Bold))
        self.title.setStyleSheet(f"color: {theme.TEXT};")
        self.title.setWordWrap(True)
        text_col.addWidget(self.title)
        text_col.addStretch(1)
        self.subtitle = QLabel()
        self.subtitle.setStyleSheet(f"color: {theme.TEXT};")
        text_col.addWidget(self.subtitle)
        lay.addLayout(text_col, 1)
        self.symbol = QLabel()
        self.symbol.setAlignment(Qt.AlignmentFlag.AlignRight
                                 | Qt.AlignmentFlag.AlignTop)
        self.symbol.setStyleSheet(f"color: {color};")
        lay.addWidget(self.symbol)

    def set_reading(self, r: Optional[cr.Reading], cd: Optional[ChartData]):
        self.subtitle.setText(r.subtitle if r else "—")
        if r is not None and cd is not None:
            text, family = _glyph(self.topic, cd)
            # Size via the stylesheet: the app stylesheet would override a
            # setFont() size on labels.
            fam = f'font-family: "{family}";' if family else \
                "font-weight: 700;"
            self.symbol.setStyleSheet(
                f"color: {TOPIC_COLORS[self.topic.key]}; font-size: "
                f"{44 if family else 30}px; {fam}")
            self.symbol.setText(text)
        else:
            self.symbol.setText("")

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.topic.key)
        super().mouseReleaseEvent(event)


class ChartReadingWidget(NarrativeMixin, QWidget):
    """Birth chart reading for the loaded chart."""

    NARRATIVE_KIND = narrative_store.CHART_READING
    profile_requested = pyqtSignal(int)
    add_profile_requested = pyqtSignal()

    def __init__(self, parent=None, ai_engine_factory: Optional[Callable] = None):
        super().__init__(parent)
        self._init_narrative(ai_engine_factory)
        self._chart: Optional[ChartData] = None
        self._name = ""
        self._individual = True
        self.readings: Dict[str, cr.Reading] = {}
        self._topic_key: Optional[str] = None
        self.report: Optional[cr.Reading] = None  # the open topic

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 12, 16, 12)
        outer.setSpacing(10)
        self.title = QLabel("Birth Chart Reading")
        self.title.setObjectName("plannerGreeting")
        outer.addWidget(self.title)

        # Profiles row
        self.profile_row = QHBoxLayout()
        self.profile_row.setSpacing(10)
        row_host = QWidget()
        row_host.setLayout(self.profile_row)
        row_scroll = QScrollArea()
        row_scroll.setWidget(row_host)
        row_scroll.setWidgetResizable(True)
        row_scroll.setFixedHeight(96)
        row_scroll.setFrameShape(QFrame.Shape.NoFrame)
        row_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        row_scroll.setStyleSheet(_CLEAR_SCROLL)
        outer.addWidget(row_scroll)
        self.profile_buttons: List[QPushButton] = []
        self.add_btn: Optional[QPushButton] = None

        self.pages = QStackedWidget()
        outer.addWidget(self.pages, 1)

        # Page 0: cards
        grid_host = QWidget()
        self.grid = QGridLayout(grid_host)
        self.grid.setSpacing(14)
        self.cards: Dict[str, ReadingCard] = {}
        for i, t in enumerate(cr.TOPICS):
            card = ReadingCard(t)
            card.clicked.connect(self.open_topic)
            self.grid.addWidget(card, i // 2, i % 2)
            self.cards[t.key] = card
        self.grid.setRowStretch(len(cr.TOPICS) // 2 + 1, 1)
        self.empty = QLabel("Calculate a chart, or pick a profile above, to "
                            "see the reading.")
        self.empty.setObjectName("plannerHeadline")
        self.empty.setWordWrap(True)
        cards_page = QWidget()
        cards_lay = QVBoxLayout(cards_page)
        cards_lay.setContentsMargins(0, 0, 0, 0)
        cards_lay.addWidget(self.empty)
        scroll = QScrollArea()
        scroll.setWidget(grid_host)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(_CLEAR_SCROLL)
        cards_lay.addWidget(scroll, 1)
        self.pages.addWidget(cards_page)

        # Page 1: topic detail
        detail_page = QWidget()
        dlay = QVBoxLayout(detail_page)
        dlay.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        self.back_btn = QPushButton("◀ All topics")
        self.back_btn.clicked.connect(self.show_cards)
        top.addWidget(self.back_btn)
        self.topic_title = QLabel()
        self.topic_title.setObjectName("plannerHeadline")
        top.addWidget(self.topic_title, 1)
        top.addWidget(self._make_ai_button(
            "Have the AI write this topic as a readable reading, using only "
            "the computed placements (provider and model from Settings → "
            "AI)"))
        dlay.addLayout(top)
        self._build_narrative_views(dlay, "plannerDetail")
        self.views.setTabText(1, "AI Reading")
        self.pages.addWidget(detail_page)

        self._render()

    # ── public ──

    def set_person(self, name: str, chart: Optional[ChartData],
                   individual: bool = True,
                   profile_id: Optional[int] = None):
        self._name = name.strip()
        self._chart = chart
        self._individual = individual
        self._profile_id = profile_id
        self.readings = ({r.topic.key: r for r in
                          cr.all_readings(chart, individual)}
                         if chart is not None else {})
        self._render()
        if self._topic_key and self._topic_key in self.readings:
            self.open_topic(self._topic_key)
        else:
            self.show_cards()

    def set_profiles(self, profiles, current_id: Optional[int] = None):
        """Rebuild the avatar row: one button per saved profile + Add."""
        while self.profile_row.count():
            item = self.profile_row.takeAt(0)
            old = item.widget()
            if old is not None:
                old.hide()  # gone now, not at the next event-loop pass
                old.setParent(None)
                old.deleteLater()
        self.profile_buttons = []
        for p in profiles:
            b = self._avatar(p.name[:1].upper() or "?", p.name,
                             selected=p.id == current_id)
            b.setToolTip(f"Load {p.name}")
            b.clicked.connect(lambda _c, pid=p.id:
                              self.profile_requested.emit(int(pid)))
            self.profile_row.addWidget(b)
            self.profile_buttons.append(b)
        add = self._avatar("+", "Add Profile", add=True)
        add.setToolTip("Enter new birth data on the Birth Data page")
        add.clicked.connect(self.add_profile_requested.emit)
        self.profile_row.addWidget(add)
        self.add_btn = add
        self.profile_row.addStretch(1)

    def open_topic(self, key: str):
        r = self.readings.get(key)
        if r is None:
            return
        self._topic_key = key
        self.report = r
        self.topic_title.setText(
            f"{r.topic.title}  ·  {r.subtitle.replace(chr(10), ', ')}")
        self.detail.setHtml(self._html(r))
        self.views.setCurrentWidget(self.detail)
        self.pages.setCurrentIndex(1)
        self._show_narrative()

    def show_cards(self):
        self.report = None
        self._topic_key = None if not self.readings else self._topic_key
        self.pages.setCurrentIndex(0)

    # ── internals ──

    def _avatar(self, letter: str, caption: str, selected: bool = False,
                add: bool = False) -> QPushButton:
        b = QPushButton()
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.setText(f"{letter}\n{caption}")
        b.setFixedSize(92, 84)
        ring = theme.GOLD if selected else theme.BORDER
        fill = theme.GOLD if add else theme.BG_INPUT
        fg = "#14100a" if add else theme.TEXT
        b.setStyleSheet(
            f"QPushButton {{ background: {fill}; color: {fg}; border: 2px "
            f"solid {ring}; border-radius: 14px; font-weight: 600; "
            f"padding: 4px; }}"
            f"QPushButton:hover {{ border-color: {theme.GOLD}; }}")
        b.setProperty("selected", selected)
        return b

    def _render(self):
        has = bool(self.readings)
        who = f" for {self._name}" if self._name else ""
        self.title.setText(f"Birth Chart Reading{who}")
        self.empty.setVisible(not has)
        for key, card in self.cards.items():
            card.setVisible(has)
            card.set_reading(self.readings.get(key), self._chart)

    def _html(self, r: cr.Reading) -> str:
        gold, dim = theme.GOLD, theme.DIM
        out = ["<div style='font-size:14px'>",
               f"<p style='font-size:15px'><i>{escape(r.paragraphs[0])}</i>"
               "</p>",
               f"<table cellpadding='5'><tr style='color:{dim}'><td>Body</td>"
               "<td>Sign</td><td>House</td><td>Nakshatra</td>"
               "<td>Dignity</td><td>Rules</td></tr>"]
        rows = r.placements + ([r.lagna_lord] if r.lagna_lord else [])
        for p in rows:
            name = p.name + (" (Lagna lord)" if p is r.lagna_lord else "")
            retro = " ℞" if p.retrograde and not (
                p.graha and p.graha.is_node) else ""
            rules = ", ".join(map(str, p.rules)) or "—"
            dignity = DIGNITY_LABEL.get(p.dignity, p.dignity.title() or "—")
            out.append(
                f"<tr><td><b>{escape(name)}</b>{retro}</td>"
                f"<td>{p.sign.full_name} {p.degrees:.1f}°</td>"
                f"<td>{p.house} <span style='color:{dim}'>("
                f"{escape(yh.HOUSE_THEMES[p.house])})</span></td>"
                f"<td>{p.nakshatra} {p.pada}</td><td>{dignity}</td>"
                f"<td>{rules}</td></tr>")
        out.append("</table>")
        out.append(f"<h3 style='color:{gold};margin-bottom:2px'>Reading</h3>")
        out += [f"<p>{escape(para)}</p>" for para in r.paragraphs[1:]]
        out.append(f"<p style='color:{dim}'>Houses are whole-sign houses "
                   "counted from the Lagna. The reading joins the standard "
                   "meanings of the planet, sign, house, nakshatra and "
                   "dignity; ✦ AI Reading writes it as prose from the same "
                   "facts.</p></div>")
        return "".join(out)

    # ── AI narrative hooks ──

    def _period(self) -> int:
        keys = [t.key for t in cr.TOPICS]
        return keys.index(self._topic_key) + 1 if self._topic_key in keys \
            else 0

    def _period_text(self, period: int) -> str:
        return cr.TOPICS[period - 1].title if period else "reading"

    def _writing_text(self, period: int) -> str:
        return f"Writing the {self._period_text(period)} reading…"

    def _narrative_hint(self) -> str:
        return ("Click ✦ AI Reading to have the AI write this topic as a "
                "readable reading. It uses only the computed placements, "
                "with the provider and model from Settings → AI.")

    def _update_ai_button(self):
        super()._update_ai_button()
        if not self.busy:
            self.ai_btn.setText(self.ai_btn.text().replace(
                "AI Narrative", "AI Reading"))

    def _narrative_request(self):
        r, cd = self.report, self._chart
        if r is None or cd is None:
            return None
        facts = cr.report_facts(cd, r)
        subject = self._name or ("you" if self._individual else "the chart")
        individual, title = self._individual, r.topic.title
        return lambda engine, on_token: engine.chart_reading_narrative(
            cd, facts, title, subject, individual, on_token=on_token)
