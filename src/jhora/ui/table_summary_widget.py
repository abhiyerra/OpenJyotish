"""AI summaries for computed tables and tabs.

* :class:`RowSummaryPanel` - click a row in a Strengths table (Shadbala,
  Bhava Bala, Vimsopaka, Ashtakavarga, Arudha, Chara Karakas, Sahamas)
  for a summary of that row, with the planet's or house's natal facts.
* :class:`TabSummaryPanel` - a summary of a whole tab (Transits →
  Transits, Transits → Chakras) from a facts function, for the day.

Both build on :class:`~jhora.ui.ai_summary_panel.AiSummaryPanel`.
"""

from __future__ import annotations

from datetime import date
from typing import Callable, Dict, NamedTuple, Optional, Tuple

from jhora.calc import placement_reading as pr
from jhora.io import narratives as narrative_store
from jhora.types.graha import Graha
from jhora.ui.ai_summary_panel import AiSummaryPanel

#: table attribute -> (title, what it measures)
STRENGTH_TABLES: Dict[str, Tuple[str, str]] = {
    "shadbala_table": (
        "Shadbala", "Six-fold planetary strength in rupas: Sthana "
        "(positional), Dig (directional), Kala (temporal), Chesta "
        "(motional), Naisargika (natural) and Drik (aspectual); Total in "
        "rupas and virupas; Rel Str relative to the strongest. BPHS minimum "
        "totals: Sun 5, Moon 6, Mars 5, Mercury 7, Jupiter 6.5, Venus 5.5, "
        "Saturn 5 rupas."),
    "bhava_bala_table": (
        "Bhava Bala", "House strength in virupas: Sthana, Drishti "
        "(aspects), Dig (directional), Adhipati (its lord's strength) and "
        "Drig; higher totals mean the house gives fuller results."),
    "vimsopaka_table": (
        "Vimsopaka Bala", "Strength across the Shadvarga divisional "
        "charts out of 20 (D1, D2, D3, D7, D9 shown); above 10 is good, "
        "above 15 very good."),
    "ak_bav_table": (
        "Bhinna Ashtakavarga", "The bindus (benefic points) this planet "
        "gives each sign (0-8); 4 or more in a sign makes its transits "
        "there favourable, 0-3 weak."),
    "ak_sp_table": (
        "Sodhya Pinda", "The Ashtakavarga total of each planet after the "
        "Trikona and Ekadhipatya reductions, used for longevity and "
        "timing calculations."),
    "ak_kakshya_table": (
        "Kakshya", "The eight sub-divisions (kakshyas) of each sign for "
        "the chosen planet; a transit is favourable while passing a "
        "kakshya whose lord gave a bindu."),
    "arudha_bhava_table": (
        "Bhava Arudha", "The Arudha (pada) of each house: how the matters "
        "of that house appear to the world."),
    "arudha_graha_table": (
        "Graha Arudha", "The Arudha (pada) of each planet: how that "
        "planet's significations are perceived."),
    "karaka_table": (
        "Chara Karaka", "Jaimini significators ranked by degree within "
        "their signs (Atma, Amatya, Bhratru, Matru, Pitru, Putra, Gnati, "
        "Dara)."),
    "sahama_table": (
        "Sahama", "Tajaka sensitive points (Punya, Vidya, Vivaha...) and "
        "the signs they fall in."),
}

_BY_NAME = {g.name.lower(): g for g in Graha}
_BY_NAME.update({g.full_name.lower(): g for g in Graha})
_BY_NAME.update({g.short_name.lower(): g for g in Graha})


class RowItem(NamedTuple):
    table: str
    headers: Tuple[str, ...]
    cells: Tuple[str, ...]


def _planet_in(cells) -> Optional[Graha]:
    for c in cells[:2]:
        key = str(c).split(" ")[0].split("-")[0].strip().lower()
        if key in _BY_NAME:
            return _BY_NAME[key]
    return None


class RowSummaryPanel(AiSummaryPanel):
    KIND = narrative_store.STRENGTH
    HINT = ("Click a row in any table above (Shadbala, Bhava Bala, "
            "Vimsopaka, Ashtakavarga, Arudha, Karakas, Sahamas) for an AI "
            "summary of it. It uses only the computed values and natal "
            "placements, with the provider and model from Settings → AI.")
    WHAT = "strength summaries"

    def show_row(self, table: str, headers, cells):
        self.show_item(RowItem(table, tuple(headers), tuple(cells)))

    def item_key(self, item):
        return (item.table, item.cells)

    def item_period(self, item) -> int:
        return narrative_store.row_period(item.table, item.cells)

    def item_title(self, item) -> str:
        title = STRENGTH_TABLES.get(item.table, (item.table, ""))[0]
        return f"{title} · {item.cells[0] if item.cells else ''}"

    def item_facts(self, chart, item) -> str:
        title, what = STRENGTH_TABLES.get(item.table, (item.table, ""))
        row = "; ".join(f"{h}: {c}" for h, c in zip(item.headers, item.cells)
                        if str(c).strip())
        lines = [f"TABLE: {title}", f"WHAT IT MEASURES: {what}",
                 f"ROW: {row}"]
        g = _planet_in(item.cells)
        if g is not None and g in chart.planets:
            lines += ["", "NATAL PLACEMENT:"] + [
                l for l in pr.planet_facts(chart, g).splitlines()
                if not l.startswith("Natal Lagna")]
        elif item.headers and item.headers[0].lower() == "house":
            try:
                lines += ["", "THE HOUSE:"] + pr.house_facts(
                    chart, int(item.cells[0])).splitlines()
            except (ValueError, IndexError):
                pass
        return "\n".join(lines)

    def request(self, eng, chart, facts, subject, individual, on_token):
        title = facts.splitlines()[0][len("TABLE: "):]
        return eng.table_narrative(
            chart, facts, title, "Say whether the values are strong or weak "
            "and what that means for this planet or house.", subject,
            individual, on_token=on_token, repair=True)


class TabSummaryPanel(AiSummaryPanel):
    """A summary of a whole tab for the day, from ``facts_fn(chart)``."""

    def __init__(self, kind: str, title: str, guidance: str,
                 facts_fn: Callable, parent=None,
                 ai_engine_factory: Optional[Callable] = None,
                 today: Optional[Callable[[], date]] = None):
        self.KIND = kind
        self._title, self._guidance = title, guidance
        self._facts_fn = facts_fn
        self._today = today or date.today
        self.HINT = (f"Click ✦ AI Summary for a summary of the {title}. It "
                     "uses only the computed positions shown here, with the "
                     "provider and model from Settings → AI.")
        self.WHAT = f"{title} summaries"
        super().__init__(parent, ai_engine_factory=ai_engine_factory)

    def summarise(self):
        if self._chart is not None:
            self.show_item(self._today())

    def item_key(self, item):
        return (self.KIND, item.isoformat())

    def item_period(self, item) -> int:
        return narrative_store.day_period(item.year, item.month, item.day)

    def item_title(self, item) -> str:
        return f"{self._title} · {item:%d %b %Y}"

    def item_facts(self, chart, item) -> str:
        return self._facts_fn(chart)

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.table_narrative(chart, facts, self._title, self._guidance,
                                   subject, individual, on_token=on_token,
                                   repair=False)
