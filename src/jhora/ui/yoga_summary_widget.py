"""Birth → Yogas: AI summary of the yoga clicked in the table.

Clicking a row calls :meth:`YogaSummaryPanel.show_yoga`, which streams a
short AI summary built only from ``yogas.report_facts`` (the yoga and the
placements of its planets). Caching, saving with the profile
(``narratives.YOGA``) and background writing come from
:class:`~jhora.ui.ai_summary_panel.AiSummaryPanel`.
"""

from __future__ import annotations

from typing import Optional, Tuple

from jhora.calc import yogas as yg
from jhora.io import narratives as narrative_store
from jhora.ui.ai_summary_panel import AiSummaryPanel

HINT = ("Click a yoga above for an AI summary of it in this chart. It uses "
        "only the detected yoga and its planets' placements, with the "
        "provider and model from Settings → AI.")

NOT_SAVED = ("Not saved: save this chart as a profile on the Birth page to "
             "keep its yoga summaries.")


def yoga_key(y: yg.YogaResult) -> Tuple:
    return (y.name, y.category, tuple(g.name for g in y.planets))


def yoga_period(y: yg.YogaResult) -> int:
    name, category, planets = yoga_key(y)
    return narrative_store.yoga_period(name, category, planets)


class YogaSummaryPanel(AiSummaryPanel):
    KIND = narrative_store.YOGA
    HINT = HINT
    WHAT = "yoga summaries"

    @property
    def yoga(self) -> Optional[yg.YogaResult]:
        return self.item

    def show_yoga(self, y: Optional[yg.YogaResult]):
        self.show_item(y)

    def item_key(self, item):
        return yoga_key(item)

    def item_period(self, item) -> int:
        return yoga_period(item)

    def item_title(self, item) -> str:
        return item.name

    def item_facts(self, chart, item) -> str:
        return yg.report_facts(chart, item)

    def request(self, eng, chart, facts, subject, individual, on_token):
        return eng.yoga_narrative(chart, facts, subject, individual,
                                  on_token=on_token)
