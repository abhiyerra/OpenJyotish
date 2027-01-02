"""Birth → Interpretation: eleven AI-written topic cards (Life Goals,
Dominant Energy, Career, Wealth, Planetary, Aspects, Relationships, Colors,
How the World Sees You, Hidden Mind Patterns, Sacred Sounds).

The same card grid and topic view as Birth → Reading
(:class:`ChartReadingWidget`), with topics and facts from
``jhora.calc.interpretation``. ✦ AI Reading writes a topic from its facts
only; readings are saved with the profile (``narratives.INTERPRETATION``).
"""

from __future__ import annotations

from html import escape

from jhora.calc import interpretation as it
from jhora.charts.chart import ChartData
from jhora.io import narratives as narrative_store
from jhora.ui import theme
from jhora.ui.chart_reading_widget import ChartReadingWidget


class InterpretationWidget(ChartReadingWidget):
    NARRATIVE_KIND = narrative_store.INTERPRETATION
    TOPICS = it.TOPICS
    PAGE_TITLE = "Interpretation"

    def _compute_readings(self, chart: ChartData, individual: bool):
        return it.all_interpretations(chart, individual)

    def _html(self, r: it.Interpretation) -> str:
        gold, dim = theme.GOLD, theme.DIM
        out = ["<div style='font-size:14px'>",
               f"<p style='font-size:15px'><i>{escape(r.intro)}</i></p>",
               f"<h3 style='color:{gold};margin-bottom:2px'>The facts</h3>"]
        for line in r.facts:
            if not line.strip():
                continue
            text = escape(line)
            if line.rstrip().endswith(":") and line.upper() == line:
                out.append(f"<p style='color:{gold}'><b>{text}</b></p>")
            else:
                out.append(f"<p style='margin:2px 0'>{text}</p>")
        out.append(f"<p style='color:{dim}'>Computed from the chart; "
                   "houses are whole-sign from the Lagna. ✦ AI Reading "
                   "writes this topic as prose from the same facts.</p>"
                   "</div>")
        return "".join(out)

    def _narrative_hint(self) -> str:
        return ("Click ✦ AI Reading to have the AI write this topic. It "
                "uses only the computed facts above, with the provider and "
                "model from Settings → AI.")

    def _ai_request(self, cd: ChartData, r, subject: str, individual: bool):
        facts = it.report_facts(cd, r)
        title = r.topic.title
        guidance = r.topic.guidance.format(
            you="you" if individual else "the chart's subject")
        return lambda engine, on_token: engine.interpretation_narrative(
            cd, facts, title, guidance, subject, individual,
            on_token=on_token)
