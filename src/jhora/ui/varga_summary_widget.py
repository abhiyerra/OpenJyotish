"""Birth → Varga: AI summary of the body clicked in the varga table.

Each row of the table is a planet (or the Lagna) in the chosen divisional
chart. Clicking it calls :meth:`VargaSummaryPanel.show_body`, which streams
a short AI summary built only from ``varga_reading.report_facts``.
Caching, saving with the profile (``narratives.VARGA``) and background
writing come from :class:`~jhora.ui.ai_summary_panel.AiSummaryPanel`.
"""

from __future__ import annotations

from typing import NamedTuple, Optional, Tuple

from jhora.calc import varga_reading as vr
from jhora.charts.varga import VargaChartData
from jhora.io import narratives as narrative_store
from jhora.types.graha import Graha
from jhora.ui.ai_summary_panel import AiSummaryPanel

HINT = ("Click a row above for an AI summary of that planet (or the Lagna) "
        "in this divisional chart, with a Prediction for the next 12 "
        "months. It uses only the computed varga and natal placements and "
        "the running dasas and transits, with the provider and model from "
        "Settings → AI.")

TIMING_MARK = "\n\n<<TIMING>>\n"


class VargaItem(NamedTuple):
    vcd: VargaChartData
    body: Optional[Graha]  # None = Lagna


def varga_key(item: VargaItem) -> Tuple:
    return (int(item.vcd.varga_level), item.vcd.variant.name,
            vr.body_name(item.body))


def varga_period(item: VargaItem, year: int = 0) -> int:
    return narrative_store.varga_period(*varga_key(item), year=year)


class VargaSummaryPanel(AiSummaryPanel):
    """Each summary ends with a Prediction for the 12 months from when it
    is written, so it is saved per year."""
    KIND = narrative_store.VARGA
    HINT = HINT
    WHAT = "varga summaries"

    def __init__(self, *args, today=None, **kwargs):
        from datetime import date
        self._today = today or date.today
        super().__init__(*args, **kwargs)

    def show_body(self, vcd: VargaChartData, body: Optional[Graha]):
        self.show_item(VargaItem(vcd, body))

    def item_key(self, item):
        return varga_key(item) + (self._today().year,)

    def item_period(self, item) -> int:
        return varga_period(item, self._today().year)

    def item_title(self, item) -> str:
        return (f"{vr.body_name(item.body)} in "
                f"{item.vcd.varga_level.short_name}")

    def item_facts(self, chart, item) -> str:
        # The timing rides along after a marker; request() splits it off.
        return (vr.report_facts(chart, item.vcd, item.body) + TIMING_MARK
                + vr.timing_facts(chart, item.vcd, item.body, self._today()))

    def request(self, eng, chart, facts, subject, individual, on_token):
        facts, _, timing = facts.partition(TIMING_MARK)
        return eng.varga_narrative(chart, facts, subject, individual,
                                   on_token=on_token, timing=timing)
