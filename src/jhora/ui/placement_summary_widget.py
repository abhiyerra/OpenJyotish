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


def planet_period(body: Optional[Graha]) -> int:
    return LAGNA_PERIOD if body is None else int(body) + 1


class PlanetSummaryPanel(AiSummaryPanel):
    """Items are a :class:`Graha`, or ``None`` for the Lagna."""
    KIND = narrative_store.PLANET
    HINT = ("Click a planet (or the Lagna) above for an AI summary of it in "
            "this chart. It uses only the computed placement, lordships, "
            "conjunctions and aspects, with the provider and model from "
            "Settings → AI.")
    WHAT = "planet summaries"

    def show_body(self, body: Optional[Graha]):
        # None is a real item here (the Lagna), so wrap it.
        self.show_item(("body", body))

    def item_key(self, item):
        return item

    def item_period(self, item) -> int:
        return planet_period(item[1])

    def item_title(self, item) -> str:
        return "Lagna" if item[1] is None else item[1].name.title()

    def item_facts(self, chart, item) -> str:
        return pr.planet_facts(chart, item[1])

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.planet_narrative(chart, facts, subject, individual,
                                    on_token=on_token)


class HouseSummaryPanel(AiSummaryPanel):
    """Items are house numbers 1-12."""
    KIND = narrative_store.HOUSE
    HINT = ("Click a house above for an AI summary of it in this chart. It "
            "uses only the computed sign, lord, occupants and aspects, with "
            "the provider and model from Settings → AI.")
    WHAT = "house summaries"

    def show_house(self, house: int):
        self.show_item(int(house))

    def item_key(self, item):
        return item

    def item_period(self, item) -> int:
        return int(item)

    def item_title(self, item) -> str:
        return f"House {item}"

    def item_facts(self, chart, item) -> str:
        return pr.house_facts(chart, int(item))

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.house_narrative(chart, facts, subject, individual,
                                   on_token=on_token)
