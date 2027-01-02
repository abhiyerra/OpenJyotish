"""Birth → Planets and Birth → Houses: AI summary of the clicked row.

:class:`PlanetSummaryPanel` summarises a planet (or the Lagna) from
``placement_reading.planet_facts``; :class:`HouseSummaryPanel` a house from
``placement_reading.house_facts``. Caching, saving with the profile
(``narratives.PLANET`` / ``narratives.HOUSE``) and background writing come
from :class:`~jhora.ui.ai_summary_panel.AiSummaryPanel`.
"""

from __future__ import annotations

from typing import Optional

from jhora.calc import placement_reading as pr
from jhora.io import narratives as narrative_store
from jhora.types.graha import Graha
from jhora.ui.ai_summary_panel import AiSummaryPanel

LAGNA_PERIOD = 100


def planet_period(body: Optional[Graha], year: int = 0) -> int:
    """year * 1000 + (Graha value + 1, or 100 for the Lagna)."""
    base = LAGNA_PERIOD if body is None else int(body) + 1
    return year * 1000 + base


class PlanetSummaryPanel(AiSummaryPanel):
    """Items are ``("body", Graha or None)``; None is the Lagna. Each
    summary ends with a Prediction for the 12 months from when it is
    written, so it is saved per year."""
    KIND = narrative_store.PLANET
    HINT = ("Click a planet (or the Lagna) above for an AI summary of it in "
            "this chart, with a Prediction for the next 12 months. It uses "
            "only the computed placement, lordships, conjunctions and "
            "aspects, and the dasas and transits that touch it, with the "
            "provider and model from Settings → AI.")
    WHAT = "planet summaries"

    def __init__(self, *args, today=None, **kwargs):
        from datetime import date
        self._today = today or date.today
        super().__init__(*args, **kwargs)

    def show_body(self, body: Optional[Graha]):
        # None is a real item here (the Lagna), so wrap it.
        self.show_item(("body", body))

    def item_key(self, item):
        return (item, self._today().year)

    def item_period(self, item) -> int:
        return planet_period(item[1], self._today().year)

    def item_title(self, item) -> str:
        return "Lagna" if item[1] is None else item[1].name.title()

    def item_facts(self, chart, item) -> str:
        return pr.planet_facts(chart, item[1])

    def request(self, eng, chart, facts, subject, individual, on_token):
        name = facts.splitlines()[0][len("BODY: "):].upper()
        body = None if name == "LAGNA" else Graha[name]
        timing = pr.planet_timing_facts(chart, body, self._today())
        return eng.planet_narrative(chart, facts, subject, individual,
                                    on_token=on_token, timing=timing)


class HouseSummaryPanel(AiSummaryPanel):
    """Items are house numbers 1-12. Each summary ends with a Prediction
    for the 12 months from when it is written, so it is saved per year
    (period = year * 100 + house)."""
    KIND = narrative_store.HOUSE
    HINT = ("Click a house above for an AI summary of it in this chart, "
            "with a Prediction for the next 12 months. It uses only the "
            "computed sign, lord, occupants and aspects, and the running "
            "dasas and slow transits, with the provider and model from "
            "Settings → AI.")
    WHAT = "house summaries"

    def __init__(self, *args, today=None, **kwargs):
        from datetime import date
        self._today = today or date.today
        super().__init__(*args, **kwargs)

    def show_house(self, house: int):
        self.show_item(int(house))

    def item_key(self, item):
        return (item, self._today().year)

    def item_period(self, item) -> int:
        return self._today().year * 100 + int(item)

    def item_title(self, item) -> str:
        return f"House {item}"

    def item_facts(self, chart, item) -> str:
        return pr.house_facts(chart, int(item))

    def request(self, eng, chart, facts, subject, individual, on_token):
        house = int(facts.split()[1])  # "HOUSE: 7 (...)"
        timing = pr.house_timing_facts(chart, house, self._today())
        return eng.house_narrative(chart, facts, subject, individual,
                                   on_token=on_token, timing=timing)
