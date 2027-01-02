"""Facts for Dasas → Reading: the running Vimshottari periods and an AI
reading of them (what the period brings, 3 things to do, 3 to avoid).

:func:`current_dasas` finds the Mahadasha, Antardasha and Pratyantardasha
running on a day, plus the Antardashas still to come in the Mahadasha.
:func:`report_facts` turns them into the plain text the AI reading is
built from.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional

from jhora.calc import yearly_horoscope as yh
from jhora.charts.chart import ChartData
from jhora.types.graha import Graha


@dataclass(frozen=True)
class CurrentDasas:
    day: date
    mahadasha: yh.DasaSpan
    antardasha: yh.DasaSpan
    pratyantardasha: Optional[yh.DasaSpan] = None
    next_antardashas: List[yh.DasaSpan] = field(default_factory=list)


def _spans(cd: ChartData):
    from jhora.dasas.vimsottari import VimsottariDasa
    chart_dict = {"planets": {g.value: {"longitude": p.longitude}
                              for g, p in cd.planets.items()},
                  "lagna_lon": cd.ascendant}
    return VimsottariDasa().compute(cd.julian_day, chart_dict)


def _span(cd: ChartData, level: str, p) -> yh.DasaSpan:
    lagna = cd.lagna.rasi.value
    house_of = {g.name.upper(): yh._house(q.rasi.value, lagna)
                for g, q in cd.planets.items()}
    return yh.DasaSpan(level, p.lord_name, p.start_date.date(),
                       p.end_date.date(), house_of.get(p.lord_name.upper()),
                       yh._owned_houses(p.lord_name, lagna))


def current_dasas(cd: ChartData, day: date) -> Optional[CurrentDasas]:
    """The Vimshottari periods running on ``day`` (None outside them)."""
    def running(p):
        return p.start_date.date() <= day < p.end_date.date()

    md = next((p for p in _spans(cd) if running(p)), None)
    if md is None:
        return None
    subs = md.sub_periods or []
    ad = next((p for p in subs if running(p)), None)
    if ad is None:
        return None
    pd = next((p for p in (ad.sub_periods or []) if running(p)), None)
    later = [p for p in subs if p.start_date.date() > day][:3]
    return CurrentDasas(
        day, _span(cd, "Mahadasha", md), _span(cd, "Antardasha", ad),
        _span(cd, "Pratyantardasha", pd) if pd is not None else None,
        [_span(cd, "Antardasha", p) for p in later])


def _lord(name: str) -> Optional[Graha]:
    try:
        return Graha[name.upper()]
    except KeyError:
        return None


def _years(a: date, b: date) -> str:
    days = (b - a).days
    if days >= 365:
        return f"{days / 365.25:.1f} years"
    if days >= 60:
        return f"{days / 30.44:.0f} months"
    return f"{days} days"


def span_line(s: yh.DasaSpan, day: date) -> str:
    left = _years(day, s.end) if s.start <= day < s.end else ""
    return (f"{s.level} of {s.lord.title()}: {s.start:%Y-%m-%d} to "
            f"{s.end:%Y-%m-%d}" + (f" ({left} left)" if left else ""))


def report_facts(cd: ChartData, cur: CurrentDasas) -> str:
    """The running periods and their lords' natal condition, as plain text
    for an AI reading."""
    from jhora.calc.placement_reading import _placement_bits
    lines = [f"DATE: {cur.day:%Y-%m-%d}",
             f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
             f"{cd.moon.rasi_name}", ""]
    periods = [cur.mahadasha, cur.antardasha]
    if cur.pratyantardasha is not None:
        periods.append(cur.pratyantardasha)
    for s in periods:
        lines.append(span_line(s, cur.day))
        g = _lord(s.lord)
        bits = _placement_bits(cd, g) if g is not None else []
        if s.rules:
            bits.append("rules houses " + ", ".join(map(str, s.rules)))
        if bits:
            lines.append(f"  {s.lord.title()} in the birth chart: "
                         + "; ".join(bits))
        if s.themes:
            lines.append(f"  Themes: {s.themes}")
    if cur.next_antardashas:
        lines += ["", "ANTARDASHAS STILL TO COME IN THIS MAHADASHA:"]
        lines += [f"- {s.lord.title()}: from {s.start:%Y-%m-%d}"
                  for s in cur.next_antardashas]
    return "\n".join(lines)
