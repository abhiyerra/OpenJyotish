"""Facts for an AI summary of one body in one divisional chart (varga).

Birth → Varga lists each planet (and the Lagna) in the chosen varga;
clicking a row asks the AI to explain that placement. The summary is
built only from :func:`report_facts`: what the varga is read for, the
body's natal (D-1) placement, and its sign, house, dignity and sign lord
in the varga.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from jhora.charts.chart import ChartData
from jhora.charts.varga import VargaChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi
from jhora.types.varga import VargaLevel, VargaVariant

#: What each varga is read for. The sixteen of BPHS (Shodasavarga) follow
#: Parashara; the rest give the meaning in common use.
VARGA_THEMES: Dict[VargaLevel, str] = {
    VargaLevel.D_1: "the body and the whole life",
    VargaLevel.D_2: "wealth and resources",
    VargaLevel.D_3: "siblings, courage and initiative",
    VargaLevel.D_4: "fortune, property and home",
    VargaLevel.D_5: "fame, authority and power",
    VargaLevel.D_6: "health, illness and adversaries",
    VargaLevel.D_7: "children and creativity",
    VargaLevel.D_8: "longevity and sudden events",
    VargaLevel.D_9: "marriage and the spouse, dharma and inner strength "
                    "(it also shows the real strength of each planet)",
    VargaLevel.D_10: "career, status and achievements",
    VargaLevel.D_11: "gains, and the troubles that come with them",
    VargaLevel.D_12: "parents and ancestry",
    VargaLevel.D_16: "vehicles, comforts and happiness",
    VargaLevel.D_20: "spiritual practice and devotion",
    VargaLevel.D_24: "learning, education and knowledge",
    VargaLevel.D_27: "strengths and weaknesses, physical stamina",
    VargaLevel.D_30: "misfortunes, troubles and their causes",
    VargaLevel.D_40: "auspicious and inauspicious effects from the "
                     "mother's line",
    VargaLevel.D_45: "character, and effects from the father's line",
    VargaLevel.D_60: "past karma; it refines every matter in the chart",
    VargaLevel.D_81: "subtle karma (the navamsa of the navamsa)",
    VargaLevel.D_108: "dharma and spiritual growth",
    VargaLevel.D_144: "subtle karma (the dwadasamsa of the dwadasamsa)",
    VargaLevel.D_150: "the finest karmic detail (nadi amsa)",
}

_DIGNITY_WORDS = {
    "exalted": "exalted", "debilitated": "debilitated",
    "moolatrikona": "in moolatrikona", "own": "in its own sign",
    "friend": "in a friend's sign", "enemy": "in an enemy's sign",
    "neutral": "in a neutral sign",
}


def varga_label(vcd: VargaChartData) -> str:
    """'D-9 Navamsa', plus the variant when it is not the default."""
    text = f"{vcd.varga_level.short_name} {vcd.varga_level.full_name}"
    if vcd.variant != VargaVariant.DEFAULT:
        text += f" ({vcd.variant.name} variant)"
    return text


def body_name(body: Optional[Graha]) -> str:
    return "Lagna" if body is None else body.name.title()


def _lord(rasi: Rasi) -> Graha:
    lord = rasi.lord
    return lord if isinstance(lord, Graha) else Graha[str(lord).upper()]


def _dignity(g: Graha, rasi: Rasi, degrees: float) -> str:
    if g.is_node:
        return ""
    from jhora.calc.dignities import DignityChecker
    return DignityChecker().get_dignity(g, rasi.value, degrees)


def _house(rasi: Rasi, lagna: Rasi) -> int:
    return (rasi.value - lagna.value) % 12 + 1


def _in_sign(vcd: VargaChartData, rasi: Rasi,
             skip: Optional[Graha]) -> List[str]:
    return [g.name.title() for g in Graha
            if g in vcd.positions and g != skip
            and vcd.positions[g].rasi == rasi]


def report_facts(cd: ChartData, vcd: VargaChartData,
                 body: Optional[Graha]) -> str:
    """One planet (``body``) or the Lagna (``None``) in one varga, as plain
    text for an AI summary prompt."""
    from jhora.calc import chart_reading as cr
    from jhora.calc import yearly_horoscope as yh
    level = vcd.varga_level
    vlagna = vcd.lagna_position.rasi
    lines = [f"VARGA: {varga_label(vcd)}",
             f"Read for: {VARGA_THEMES.get(level, 'its own matters')}",
             f"BODY: {body_name(body)}",
             f"Natal (D-1) Lagna: {cd.lagna.rasi.full_name}; "
             f"{level.short_name} Lagna: {vlagna.full_name}"]

    # Natal placement
    p = cr.placement(cd, body)
    natal = [f"{p.sign.full_name} {p.degrees:.1f}°"]
    if body is not None:
        natal.append(f"house {p.house} from Lagna "
                     f"({yh.HOUSE_THEMES[p.house]})")
        if p.dignity and p.dignity != "node":
            natal.append(f"dignity {p.dignity}")
        if p.retrograde and not body.is_node:
            natal.append("retrograde")
        if p.rules:
            natal.append("rules houses " + ", ".join(map(str, p.rules)))
    lines.append("Natal (D-1): " + "; ".join(natal))

    # The varga placement
    vp = vcd.lagna_position if body is None else vcd.positions[body]
    house = _house(vp.rasi, vlagna)
    here = [f"{vp.rasi.full_name} {vp.degrees_in_rasi:.1f}°"]
    if body is not None:
        here.append(f"house {house} from the {level.short_name} Lagna "
                    f"({yh.HOUSE_THEMES[house]})")
        dig = _dignity(body, vp.rasi, vp.degrees_in_rasi)
        if dig in _DIGNITY_WORDS:
            here.append(_DIGNITY_WORDS[dig])
    lines.append(f"In the {level.short_name}: " + "; ".join(here))
    vargottama = vp.rasi == p.sign and level != VargaLevel.D_1
    lines.append(f"Vargottama (same sign as in the D-1): "
                 f"{'yes' if vargottama else 'no'}")

    lord = _lord(vp.rasi)
    if lord != body and lord in vcd.positions:
        lp = vcd.positions[lord]
        bits = [f"{lp.rasi.full_name}",
                f"house {_house(lp.rasi, vlagna)} from the "
                f"{level.short_name} Lagna"]
        dig = _dignity(lord, lp.rasi, lp.degrees_in_rasi)
        if dig in _DIGNITY_WORDS:
            bits.append(_DIGNITY_WORDS[dig])
        lines.append(f"Sign lord {lord.name.title()} in the "
                     f"{level.short_name}: " + "; ".join(bits))
    elif lord == body:
        lines.append(f"Sign lord: {lord.name.title()} itself")

    with_it = _in_sign(vcd, vp.rasi, body)
    label = "Planets in the Lagna sign" if body is None else "With it"
    lines.append(f"{label} in the {level.short_name}: "
                 + (", ".join(with_it) if with_it else "none"))
    return "\n".join(lines)


def timing_facts(cd: ChartData, vcd: VargaChartData, body: Optional[Graha],
                 today=None) -> str:
    """Timing for one body (or the Lagna) in one varga over the next 12
    months, as plain text for the AI's Prediction. Dasas are read in the
    varga (a planet's period brings out what its varga placement
    promises); transits are read in the birth chart (D-1), as usual."""
    from datetime import date, timedelta
    from jhora.calc import dasa_reading as dr
    from jhora.calc import placement_reading as pr
    today = today or date.today()
    until = today + timedelta(days=365)
    level = vcd.varga_level.short_name
    vlagna = vcd.lagna_position.rasi
    ref = vlagna if body is None else vcd.positions[body].rasi
    ref_name = "the Lagna" if body is None else body.name.title()
    lines = [f"PREDICTION WINDOW: {today:%Y-%m-%d} to {until:%Y-%m-%d}",
             f"VARGA: {varga_label(vcd)} ({VARGA_THEMES.get(vcd.varga_level, '')})"]
    cur = dr.current_dasas(cd, today)
    if cur is not None:
        lines.append(f"RUNNING DASAS, their lords in the {level}:")
        periods = [cur.mahadasha, cur.antardasha]
        if cur.pratyantardasha is not None:
            periods.append(cur.pratyantardasha)
        for s in periods:
            g = Graha[s.lord.upper()]
            p = vcd.positions.get(g)
            if p is None:
                continue
            if g == body:
                rel = " - this body's own period"
            elif body is None:
                rel = ""
            else:
                rel = f", house {_house(p.rasi, ref)} from {ref_name}"
            lines.append(
                f"- {s.level} of {s.lord.title()} until {s.end:%Y-%m-%d}: "
                f"in {p.rasi.full_name}, house {_house(p.rasi, vlagna)} "
                f"from the {level} Lagna{rel}")
    if body is not None:
        own = pr._periods_of(cd, body, today, until)
        if own:
            lines.append(f"{body.name.upper()}'S OWN PERIODS STARTING IN "
                         "THE WINDOW:")
            lines += [f"- {lvl} of {body.name.title()} (within "
                      f"{parent.title()}): {a:%Y-%m-%d} to {b:%Y-%m-%d}"
                      for lvl, parent, a, b in own[:6]]
        natal = pr.planet_timing_facts(cd, body, today).splitlines()
        start = next((i for i, l in enumerate(natal)
                      if l.startswith("SLOW TRANSITS OVER NATAL")), None)
        if start is not None:
            block = [natal[start]]
            for line in natal[start + 1:]:
                if not line.startswith("- "):
                    break
                block.append(line)
            block[0] = block[0].replace("SLOW TRANSITS", "D-1 SLOW TRANSITS")
            lines += block
    else:
        first = pr.house_timing_facts(cd, 1, today).splitlines()
        i = next((k for k, l in enumerate(first)
                  if l.startswith("SLOW TRANSITS")), None)
        if i is not None:
            lines.append("D-1 SLOW TRANSITS OVER THE 1st HOUSE:")
            lines += [l for l in first[i + 1:] if l.startswith("- ")]
    return "\n".join(lines)
