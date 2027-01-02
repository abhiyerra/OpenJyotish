"""Facts for AI summaries of one planet (Birth → Planets) or one house
(Birth → Houses).

Each summary is built only from these facts. Houses are counted whole-sign
from the Lagna, as the rest of the readings do; a house's bhava cusp from
the Houses table is given alongside.
"""

from __future__ import annotations

from typing import List, Optional

from jhora.charts.chart import ChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi


def _sign(lon: float) -> int:
    return int(lon // 30) % 12


def _names(gs) -> str:
    return ", ".join(g.name.title() for g in gs) if gs else "none"


def _occupants(cd: ChartData, sign: int,
               skip: Optional[Graha] = None) -> List[Graha]:
    from jhora.calc.drishti import ALL_GRAHAS
    return [g for g in ALL_GRAHAS if g in cd.planets and g != skip
            and _sign(cd.planets[g].longitude) == sign]


def _placement_bits(cd: ChartData, g: Graha) -> List[str]:
    from jhora.calc import chart_reading as cr
    from jhora.calc import yearly_horoscope as yh
    p = cr.placement(cd, g)
    bits = [f"{p.sign.full_name} {p.degrees:.1f}°",
            f"house {p.house} ({yh.HOUSE_THEMES[p.house]})"]
    if p.dignity and p.dignity != "node":
        bits.append(f"dignity {p.dignity}")
    if p.retrograde and not g.is_node:
        bits.append("retrograde")
    return bits


def planet_facts(cd: ChartData, body: Optional[Graha]) -> str:
    """One planet (or the Lagna, ``body`` None) as plain text for an AI
    summary prompt."""
    from jhora.calc import chart_reading as cr
    from jhora.calc import yearly_horoscope as yh
    from jhora.calc.drishti import aspects_point, houses_aspected, receives
    p = cr.placement(cd, body)
    lagna = cd.lagna.rasi.value
    lines = [f"BODY: {p.name}",
             f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
             f"{cd.moon.rasi_name}"]
    src = cd.lagna if body is None else cd.planets[body]
    naks_lord = src.nakshatra.lord
    naks_lord = getattr(naks_lord, "name", str(naks_lord)).title()
    if body is None:
        lines.append(f"Rising sign: {p.sign.full_name} {p.degrees:.1f}°")
    else:
        bits = _placement_bits(cd, body)
        if p.rules:
            bits.append("rules houses " + ", ".join(map(str, p.rules)))
        lines.append("Placement: " + "; ".join(bits))
    lines.append(f"Nakshatra: {p.nakshatra} pada {p.pada} "
                 f"(nakshatra lord {naks_lord})")

    if body is not None:
        lons = {g: q.longitude for g, q in cd.planets.items()}
        from jhora.calc.combustion import combust_planets
        from jhora.calc.gandanta import gandanta_planets
        from jhora.calc.avastha import avasthas
        notes = []
        if body in combust_planets(
                lons, cd.planet(Graha.SUN).longitude,
                {g: q.is_retrograde for g, q in cd.planets.items()}):
            notes.append("combust (too close to the Sun)")
        if body in gandanta_planets(lons):
            notes.append("gandanta (at a water-fire sign junction)")
        av = avasthas(lons).get(body, "")
        if av:
            notes.append(f"avastha (age state) {av}")
        if notes:
            lines.append("Condition: " + "; ".join(notes))

    lord = cr._lord_of(p.sign)
    if lord != body:
        lines.append(f"Sign lord {lord.name.title()}: "
                     + "; ".join(_placement_bits(cd, lord)))
    sign = p.sign.value
    lines.append("With it in the same sign: "
                 + _names(_occupants(cd, sign, body)))
    if body is None:
        lines.append("Planets aspecting the Lagna: "
                     + _names(aspects_point(cd, cd.ascendant)))
    else:
        cast = houses_aspected(body, sign, lagna)
        lines.append("Aspects (graha drishti) houses: "
                     + ", ".join(f"{h} ({yh.HOUSE_THEMES[h]})" for h in cast))
        lines.append("Aspected by: " + _names(receives(cd).get(body, [])))
    return "\n".join(lines)


def house_facts(cd: ChartData, house: int) -> str:
    """One house (1-12) as plain text for an AI summary prompt."""
    from jhora.calc import chart_reading as cr
    from jhora.calc import yearly_horoscope as yh
    from jhora.calc.drishti import aspects_point
    lagna = cd.lagna.rasi.value
    sign = Rasi((lagna + house - 1) % 12)
    lord = cr._lord_of(sign)
    lines = [f"HOUSE: {house} ({yh.HOUSE_THEMES[house]})",
             f"Natal Lagna: {cd.lagna.rasi.full_name}",
             f"Sign (whole sign from the Lagna): {sign.full_name}"]
    if len(cd.house_cusps) >= house:
        cusp = cd.house_cusps[house - 1]
        lines.append(f"Bhava cusp: {cusp % 30:.1f}° "
                     f"{Rasi.from_longitude(cusp).full_name}")
    lord_p = cr.placement(cd, lord)
    bits = _placement_bits(cd, lord)
    if lord_p.rules:
        bits.append("also rules houses "
                    + ", ".join(str(h) for h in lord_p.rules if h != house)
                    if len(lord_p.rules) > 1 else "rules only this house")
    lines.append(f"House lord {lord.name.title()}: " + "; ".join(bits))
    occ = _occupants(cd, sign.value)
    if occ:
        lines.append("Planets in the house:")
        for g in occ:
            lines.append(f"- {g.name.title()}: "
                         + "; ".join(_placement_bits(cd, g)))
    else:
        lines.append("Planets in the house: none")
    lines.append("Planets aspecting the house: "
                 + _names(aspects_point(cd, sign.value * 30 + 15)))
    return "\n".join(lines)


# ── Birth → Houses: timing facts for a Prediction ───────────────────────

#: Slow movers whose transits set the tone of a house for months.
SLOW = (Graha.JUPITER, Graha.SATURN, Graha.RAHU, Graha.KETU)


def _link(cd: ChartData, g: Graha, house: int) -> str:
    """How a planet touches a natal house: rules, occupies, aspects."""
    from jhora.calc import chart_reading as cr
    from jhora.calc.drishti import houses_aspected
    lagna = cd.lagna.rasi.value
    p = cr.placement(cd, g)
    bits = []
    if house in p.rules:
        bits.append("rules this house")
    if p.house == house:
        bits.append("occupies this house")
    if house in houses_aspected(g, p.sign.value, lagna):
        bits.append("aspects this house")
    return ", ".join(bits) or "no direct link to this house"


def _transit_spells(cd: ChartData, g: Graha, start, days: int = 366,
                    step: int = 3):
    """(sign, first day, last day) runs of a planet's sidereal sign."""
    from datetime import timedelta
    from jhora.calc import yearly_horoscope as yh
    pos = yh._position_fn(cd)
    runs = []
    for k in range(0, days + 1, step):
        d = start + timedelta(days=k)
        sign = int(pos(g, yh._jd(d))[0] // 30) % 12
        if runs and runs[-1][0] == sign:
            runs[-1][2] = d
        else:
            runs.append([sign, d, d])
    return [tuple(r) for r in runs]


def house_timing_facts(cd: ChartData, house: int, today=None) -> str:
    """Dasa and transit timing for one house over the next 12 months, as
    plain text for the AI's Prediction."""
    from datetime import date, timedelta
    from jhora.calc import dasa_reading as dr
    from jhora.calc.ashtakavarga import sarva_ashtakavarga
    from jhora.calc.drishti import aspects_from
    today = today or date.today()
    until = today + timedelta(days=365)
    lagna = cd.lagna.rasi.value
    sign = (lagna + house - 1) % 12
    lines = [f"PREDICTION WINDOW: {today:%Y-%m-%d} to {until:%Y-%m-%d}"]
    try:
        sav = sarva_ashtakavarga(cd)[sign]
        lines.append(f"Sarvashtakavarga of this house: {sav} bindus "
                     f"({'strong' if sav >= 28 else 'below average'}; "
                     "transits here give fuller results when strong)")
    except Exception:
        pass

    cur = dr.current_dasas(cd, today)
    if cur is not None:
        lines.append("RUNNING DASAS:")
        periods = [cur.mahadasha, cur.antardasha]
        if cur.pratyantardasha is not None:
            periods.append(cur.pratyantardasha)
        for s in periods:
            g = Graha[s.lord.upper()]
            lines.append(f"- {s.level} of {s.lord.title()} until "
                         f"{s.end:%Y-%m-%d}: {_link(cd, g, house)}")
        coming = [s for s in cur.next_antardashas if s.start <= until]
        if cur.antardasha.end <= until and coming:
            s = coming[0]
            g = Graha[s.lord.upper()]
            lines.append(f"- Next Antardasha of {s.lord.title()} from "
                         f"{s.start:%Y-%m-%d}: {_link(cd, g, house)}")

    lines.append("SLOW TRANSITS OVER THIS HOUSE (dates approximate):")
    any_hit = False
    for g in SLOW:
        for s, a, b in _transit_spells(cd, g, today):
            how = []
            if s == sign:
                how.append("in the house")
            elif any(x.target_sign_index == sign for x in aspects_from(g, s)):
                how.append("aspecting it from "
                           f"{Rasi(s).full_name} (house "
                           f"{(s - lagna) % 12 + 1})")
            if how:
                any_hit = True
                lines.append(f"- {g.name.title()} {how[0]}: "
                             f"{a:%Y-%m-%d} to {min(b, until):%Y-%m-%d}")
    if not any_hit:
        lines.append("- none of Jupiter, Saturn, Rahu or Ketu touches this "
                     "house in the window")
    return "\n".join(lines)
