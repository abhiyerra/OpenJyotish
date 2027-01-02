"""Birth → Interpretation: eleven topic cards, each built from computed
facts and written up by the AI (like Birth → Reading).

Every topic's facts come from the engine, following majority practice:
purusharthas by house groups, elements and modalities by sign, the
tenth/second/eleventh/seventh houses and their lords, Jaimini chara
karakas and arudhas, graha drishti, functional benefics per lagna
(B.V. Raman) for colours, and the planets' beeja mantras, Ishta and Palana
Devata and the naming syllable for sacred sounds.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple

from jhora.calc import chart_reading as cr
from jhora.charts.chart import ChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi

SEVEN = (Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY, Graha.JUPITER,
         Graha.VENUS, Graha.SATURN)
NINE = SEVEN + (Graha.RAHU, Graha.KETU)

#: Planet colours (BPHS ch. 3, with the usual colours for the nodes).
PLANET_COLORS: Dict[Graha, str] = {
    Graha.SUN: "copper red and orange",
    Graha.MOON: "white and silver",
    Graha.MARS: "blood red",
    Graha.MERCURY: "green",
    Graha.JUPITER: "yellow and gold",
    Graha.VENUS: "white, cream and pastel shades",
    Graha.SATURN: "black and dark blue",
    Graha.RAHU: "smoky grey",
    Graha.KETU: "grey and mixed colours",
}

#: Purusharthas by house group (Dharma 1-5-9, Artha 2-6-10, Kama 3-7-11,
#: Moksha 4-8-12).
PURUSHARTHAS: Tuple[Tuple[str, Tuple[int, ...], str], ...] = (
    ("Dharma", (1, 5, 9), "purpose, ethics, learning and faith"),
    ("Artha", (2, 6, 10), "wealth, work and achievement"),
    ("Kama", (3, 7, 11), "desires, relationships and gains"),
    ("Moksha", (4, 8, 12), "inner peace, transformation and release"),
)

_ELEMENTS = ("fire", "earth", "air", "water")
_MODALITIES = ("movable", "fixed", "dual")


@dataclass(frozen=True)
class InterpTopic(cr.Topic):
    """A topic card: ``bodies`` picks the card glyph; ``guidance`` tells
    the AI what this section must cover."""
    guidance: str = ""


TOPICS: Tuple[InterpTopic, ...] = (
    InterpTopic("life_goals", "Life Goals Analysis", (Graha.JUPITER,),
                "The four aims of life (purusharthas) each rule three "
                "houses: Dharma 1-5-9, Artha 2-6-10, Kama 3-7-11 and Moksha "
                "4-8-12. Where the planets gather shows which aims drive "
                "{you}.",
                "Rank the four aims by the planets and lords in their "
                "houses, then say what each means in practice."),
    InterpTopic("dominant_energy", "Your Dominant Energy", (Graha.SUN,),
                "The balance of elements (fire, earth, air, water) and "
                "modalities (movable, fixed, dual) across the Lagna and "
                "planets, with the strongest planet, shows the natural "
                "temperament of {you}.",
                "Name the dominant and weakest element and modality and the "
                "strongest planet, and what that temperament looks like."),
    InterpTopic("career", "Career Insights", (Graha.SATURN,),
                "Career is read from the 10th house and its lord, the "
                "Amatya Karaka (the career significator in Jaimini) and the "
                "Dasamsa (D-10).",
                "Describe suitable fields and work styles, strengths and "
                "what to watch, from the 10th house, its lord, the Amatya "
                "Karaka and the D-10."),
    InterpTopic("wealth", "Wealth Insights", (Graha.JUPITER,),
                "Wealth is read from the 2nd house (savings) and the 11th "
                "(income and gains), their lords, Jupiter, and the wealth "
                "yogas present.",
                "Describe how money tends to come and stay, the strengths "
                "and risks, from the 2nd and 11th houses, their lords, "
                "Jupiter and the yogas given."),
    InterpTopic("planetary", "Planetary Insights", (Graha.MOON,),
                "Each planet's sign, house, dignity and Shadbala strength "
                "shows which energies are strong and which need support.",
                "Give one short paragraph per planet (Sun to Saturn, then "
                "the nodes), naming the strongest and weakest."),
    InterpTopic("aspects", "Aspects Insights", (Graha.MARS,),
                "Graha drishti: every planet aspects the 7th sign from it; "
                "Mars also the 4th and 8th, Jupiter the 5th and 9th, Saturn "
                "the 3rd and 10th, the nodes the 5th and 9th.",
                "Explain the most important aspects given (mutual aspects "
                "and conjunctions first) and what each links."),
    InterpTopic("relationships", "Relationship Insights", (Graha.VENUS,),
                "Relationships are read from the 7th house and its lord, "
                "Venus, the Dara Karaka (the spouse significator in "
                "Jaimini) and the Upapada (UL).",
                "Describe what {you} seek and offer in partnership, likely "
                "partner traits and what helps, from the facts given."),
    InterpTopic("colors", "Your Favorable and Unfavorable Colors",
                (Graha.VENUS,),
                "Colours follow the planets (BPHS). Favourable colours are "
                "those of the functional benefics for the Lagna; colours of "
                "functional malefics are best used sparingly.",
                "List the favourable colours and the ones to use sparingly "
                "exactly as given (with the planet behind each), and how to "
                "use them in clothing and surroundings."),
    InterpTopic("world_sees", "How the World Sees You", (Graha.SUN,),
                "The Arudha Lagna (AL) is the image others form of {you}; "
                "the Lagna is the self behind it. Planets in and aspecting "
                "the AL colour that image.",
                "Contrast the inner self (Lagna) with the public image "
                "(Arudha Lagna) and what shapes it."),
    InterpTopic("hidden_mind", "Hidden Mind Patterns", (Graha.KETU,),
                "The Moon is the mind; the 8th house holds what is hidden "
                "and the 12th the subconscious and sleep; Ketu shows old, "
                "automatic patterns.",
                "Describe the emotional patterns and hidden tendencies, "
                "with gentle, practical ways to work with them."),
    InterpTopic("sacred_sounds", "Sacred Sounds Based on Your Birth Chart",
                (Graha.JUPITER,),
                "Sound remedies follow the chart: the naming syllable of "
                "the Moon's nakshatra pada, the beeja mantras of the key "
                "planets, and the Ishta and Palana Devata (Jaimini).",
                "Give each mantra and syllable exactly as written in the "
                "facts (never invent or alter a mantra), say what each is "
                "for and how and when to chant it."),
)

_TOPIC_BY_KEY = {t.key: t for t in TOPICS}


@dataclass
class Interpretation:
    topic: InterpTopic
    subtitle: str
    facts: List[str] = field(default_factory=list)
    intro: str = ""


# ── helpers ──────────────────────────────────────────────────────────────

def _sign(lon: float) -> int:
    return int(lon // 30) % 12


def _house(cd: ChartData, g: Graha) -> int:
    return (_sign(cd.planets[g].longitude) - cd.lagna.rasi.value) % 12 + 1


def _planets_dict(cd: ChartData):
    return {g: {"longitude": p.longitude} for g, p in cd.planets.items()}


def _bits(cd: ChartData, g: Graha) -> str:
    from jhora.calc.placement_reading import _placement_bits
    p = cr.placement(cd, g)
    bits = _placement_bits(cd, g)
    if p.rules:
        bits.append("rules houses " + ", ".join(map(str, p.rules)))
    return "; ".join(bits)


def _names(gs) -> str:
    return ", ".join(g.name.title() for g in gs) if gs else "none"


def _in_sign(cd: ChartData, sign: int) -> List[Graha]:
    return [g for g in NINE if g in cd.planets
            and _sign(cd.planets[g].longitude) == sign]


def _shadbala(cd: ChartData) -> Dict[Graha, float]:
    try:
        from jhora.calc.shadbala import ShadbalaComputer
        # Shadbala is defined for the seven planets, not the nodes.
        return {g: r.total_rupa
                for g, r in ShadbalaComputer(cd).compute().items()
                if g in SEVEN}
    except Exception:
        return {}


def _karakas(cd: ChartData):
    from jhora.calc.karaka import compute_chara_karakas, karaka_dict
    return karaka_dict(compute_chara_karakas(_planets_dict(cd)))


def _house_line(cd: ChartData, h: int) -> List[str]:
    from jhora.calc.placement_reading import house_facts
    return [line for line in house_facts(cd, h).splitlines()
            if not line.startswith("Natal Lagna")]


# ── the topics ───────────────────────────────────────────────────────────

def _life_goals(cd: ChartData):
    lagna = cd.lagna.rasi.value
    rows, counts = [], {}
    for aim, houses, meaning in PURUSHARTHAS:
        occ = [g for g in NINE if g in cd.planets and _house(cd, g) in houses]
        counts[aim] = len(occ)
        lords = []
        for h in houses:
            lord = cr._lord_of(Rasi((lagna + h - 1) % 12))
            lords.append(f"{h}: {lord.name.title()} in house "
                         f"{_house(cd, lord)}")
        rows.append(f"{aim} (houses {', '.join(map(str, houses))}; "
                    f"{meaning}): planets {_names(occ)}; lords "
                    + "; ".join(lords))
    ranked = sorted(counts, key=lambda a: -counts[a])
    rows.append("Ranked by planets: " + ", ".join(
        f"{a} {counts[a]}" for a in ranked))
    return f"Strongest aim: {ranked[0]}", rows


def _dominant_energy(cd: ChartData):
    from jhora.calc.dignities import SIGN_TATTVA
    bodies = [("Lagna", cd.lagna.rasi.value)] + [
        (g.name.title(), _sign(cd.planets[g].longitude))
        for g in SEVEN if g in cd.planets]
    elem = {e: [] for e in _ELEMENTS}
    mode = {m: [] for m in _MODALITIES}
    for name, s in bodies:
        elem[SIGN_TATTVA[s]].append(name)
        mode[_MODALITIES[s % 3]].append(name)
    rows = ["Elements (Lagna and the seven planets): " + "; ".join(
        f"{e} {len(v)} ({', '.join(v) or '-'})" for e, v in elem.items()),
        "Modalities: " + "; ".join(
        f"{m} {len(v)} ({', '.join(v) or '-'})" for m, v in mode.items())]
    top_e = max(elem, key=lambda e: len(elem[e]))
    top_m = max(mode, key=lambda m: len(mode[m]))
    bal = _shadbala(cd)
    if bal:
        order = sorted(bal, key=lambda g: -bal[g])
        rows.append(f"Strongest planet by Shadbala: {order[0].name.title()} "
                    f"({bal[order[0]]:.1f} rupas); weakest: "
                    f"{order[-1].name.title()} ({bal[order[-1]]:.1f})")
    ak = _karakas(cd).get("AK")
    if ak is not None:
        rows.append(f"Atma Karaka (soul significator): "
                    f"{ak.graha.name.title()}")
    return f"{top_e.title()} · {top_m.title()}", rows


def _career(cd: ChartData):
    rows = _house_line(cd, 10)
    amk = _karakas(cd).get("AmK")
    if amk is not None:
        rows.append(f"Amatya Karaka {amk.graha.name.title()}: "
                    + _bits(cd, amk.graha))
    from jhora.charts.varga import VargaChartComputer
    from jhora.types.varga import VargaLevel
    d10 = VargaChartComputer().compute(cd, VargaLevel.D_10)
    dl = d10.lagna_position.rasi
    tenth = Rasi((dl.value + 9) % 12)
    in10 = [g.name.title() for g in NINE if g in d10.positions
            and d10.positions[g].rasi == tenth]
    rows.append(f"D-10 Lagna {dl.full_name} (lord "
                f"{cr._lord_of(dl).name.title()}); D-10 10th house "
                f"{tenth.full_name}, planets there: "
                f"{', '.join(in10) or 'none'}")
    lord = cr._lord_of(Rasi((cd.lagna.rasi.value + 9) % 12))
    return f"10th lord {lord.name.title()}", rows


def _wealth(cd: ChartData):
    from jhora.calc.yogas import detect_all
    rows = ["2nd HOUSE:"] + _house_line(cd, 2) + ["", "11th HOUSE:"] + \
        _house_line(cd, 11)
    rows.append("Jupiter (natural significator of wealth): "
                + _bits(cd, Graha.JUPITER))
    ys = [y for y in detect_all(cd)
          if any(k in (y.category + " " + y.name)
                 for k in ("Dhana", "Lakshmi", "Raja", "Poverty",
                           "Daridra"))]
    rows.append("Wealth-related yogas: " + ("; ".join(
        f"{y.name} ({y.category}, {y.strength}: "
        f"{_names(y.planets)})" for y in ys) if ys else "none detected"))
    lagna = cd.lagna.rasi.value
    l2 = cr._lord_of(Rasi((lagna + 1) % 12))
    l11 = cr._lord_of(Rasi((lagna + 10) % 12))
    return f"2nd lord {l2.name.title()} · 11th lord {l11.name.title()}", rows


def _planetary(cd: ChartData):
    bal = _shadbala(cd)
    rows = []
    for g in NINE:
        if g in cd.planets:
            s = f"; Shadbala {bal[g]:.1f} rupas" if g in bal else ""
            rows.append(f"{g.name.title()}: {_bits(cd, g)}{s}")
    if bal:
        order = sorted(bal, key=lambda g: -bal[g])
        rows.append(f"Strongest: {order[0].name.title()}; weakest: "
                    f"{order[-1].name.title()}")
        return f"Strongest: {order[0].name.title()}", rows
    return "Nine planets", rows


def _aspects(cd: ChartData):
    from jhora.calc.drishti import drishti
    give = drishti(cd)
    lagna = cd.lagna.rasi.value
    rows, mutual = [], []
    for g, asps in give.items():
        houses = [(a.target_sign_index - lagna) % 12 + 1 for a in asps]
        hit = [t for t in give if t != g and any(
            a.target_sign_index == _sign(cd.planets[t].longitude)
            for a in asps)]
        rows.append(f"{g.name.title()} (house {_house(cd, g)}) aspects "
                    f"houses {', '.join(map(str, sorted(houses)))}; "
                    f"planets {_names(hit)}")
        for t in hit:
            back = any(a.target_sign_index == _sign(cd.planets[g].longitude)
                       for a in give.get(t, []))
            pair = tuple(sorted((g.name.title(), t.name.title())))
            if back and pair not in mutual:
                mutual.append(pair)
    conj = []
    for s in range(12):
        occ = _in_sign(cd, s)
        if len(occ) > 1:
            conj.append(f"{Rasi(s).full_name}: {_names(occ)}")
    rows.append("Mutual aspects: " + ("; ".join(
        f"{a} and {b}" for a, b in mutual) or "none"))
    rows.append("Conjunctions (same sign): " + ("; ".join(conj) or "none"))
    return f"{len(mutual)} mutual aspects", rows


def _relationships(cd: ChartData):
    from jhora.calc.arudha import upapada
    rows = _house_line(cd, 7)
    rows.append("Venus (natural significator of love): "
                + _bits(cd, Graha.VENUS))
    dk = _karakas(cd).get("DK")
    if dk is not None:
        rows.append(f"Dara Karaka {dk.graha.name.title()}: "
                    + _bits(cd, dk.graha))
    ul = upapada(cd.ascendant, _planets_dict(cd))
    rows.append(f"Upapada (UL): {ul.full_name}, house "
                f"{(ul.value - cd.lagna.rasi.value) % 12 + 1}; planets "
                f"there: {_names(_in_sign(cd, ul.value))}; lord "
                f"{cr._lord_of(ul).name.title()}")
    lord = cr._lord_of(Rasi((cd.lagna.rasi.value + 6) % 12))
    return f"7th lord {lord.name.title()}", rows


def _colors(cd: ChartData):
    from jhora.calc.remedies import _BENEFICS, _YOGAKARAKA
    lagna = cd.lagna.rasi.value
    good = _BENEFICS[lagna]
    lord = cr._lord_of(cd.lagna.rasi)
    yk = _YOGAKARAKA.get(lagna)
    rows = [f"Lagna {cd.lagna.rasi.full_name}; functional benefics "
            f"(B.V. Raman): {_names(sorted(good))}"
            + (f"; yogakaraka {yk.name.title()}" if yk else "")]
    fav = sorted(good, key=lambda g: (g != lord, g != yk, g.value))
    rows.append("FAVOURABLE colours:")
    rows += [f"- {PLANET_COLORS[g]} ({g.name.title()}"
             + (", Lagna lord" if g == lord else "")
             + (", yogakaraka" if g == yk else "") + ")" for g in fav]
    bad = [g for g in SEVEN if g not in good]
    rows.append("USE SPARINGLY (functional malefics):")
    rows += [f"- {PLANET_COLORS[g]} ({g.name.title()})" for g in bad]
    rows.append(f"Nodes: {PLANET_COLORS[Graha.RAHU]} (Rahu), "
                f"{PLANET_COLORS[Graha.KETU]} (Ketu) - best kept minor")
    first = fav[0] if fav else lord
    return f"Best: {PLANET_COLORS[first].split(' and ')[0].split(',')[0]}", \
        rows


def _world_sees(cd: ChartData):
    from jhora.calc.arudha import bhava_arudha
    al = bhava_arudha(1, cd.ascendant, _planets_dict(cd))
    lagna = cd.lagna.rasi
    rows = [f"Lagna (the self): {lagna.full_name} "
            f"{cd.lagna.degrees_in_rasi:.1f}°; planets in the Lagna: "
            f"{_names(_in_sign(cd, lagna.value))}",
            f"Lagna lord {cr._lord_of(lagna).name.title()}: "
            + _bits(cd, cr._lord_of(lagna)),
            f"Arudha Lagna (the image): {al.full_name}, house "
            f"{(al.value - lagna.value) % 12 + 1} from the Lagna; planets "
            f"in the AL: {_names(_in_sign(cd, al.value))}",
            f"AL lord {cr._lord_of(al).name.title()}: "
            + _bits(cd, cr._lord_of(al))]
    from jhora.calc.drishti import aspects_point
    rows.append("Planets aspecting the AL: "
                + _names(aspects_point(cd, al.value * 30 + 15)))
    rows.append("Sun (public self): " + _bits(cd, Graha.SUN))
    return f"Arudha Lagna: {al.full_name}", rows


def _hidden_mind(cd: ChartData):
    from jhora.calc.placement_reading import planet_facts
    moon = [line for line in planet_facts(cd, Graha.MOON).splitlines()
            if not line.startswith(("BODY", "Natal Lagna"))]
    rows = ["MOON (the mind):"] + moon
    rows += ["", "8th HOUSE (the hidden):"] + _house_line(cd, 8)
    rows += ["", "12th HOUSE (the subconscious):"] + _house_line(cd, 12)
    rows.append("Ketu (old patterns): " + _bits(cd, Graha.KETU))
    return f"Moon in {cd.moon.rasi_name}", rows


def _sacred_sounds(cd: ChartData):
    from jhora.calc.avakahada import avakahada
    from jhora.calc.remedies import (MANTRA, _BENEFICS, _devata_for_house,
                                     _mantra_target)
    av = avakahada(cd.moon.longitude)
    lord = cr._lord_of(cd.lagna.rasi)
    naks_lord = cd.moon.nakshatra.lord
    naks_lord = naks_lord if isinstance(naks_lord, Graha) else \
        Graha[str(naks_lord).upper()]
    rows = [f"Naming syllable (Moon in {av['nakshatra']} pada {av['pada']}): "
            f"\"{av['nama_syllable']}\""]
    picks = [("Lagna lord", lord), ("Moon's nakshatra lord", naks_lord)]
    bal = _shadbala(cd)
    if bal:
        weak = _mantra_target(bal, _BENEFICS[cd.lagna.rasi.value])
        picks.append(("planet most in need of support", weak))
    seen = set()
    rows.append("BEEJA MANTRAS (exact text, with the traditional count):")
    for role, g in picks:
        if g in seen:
            continue
        seen.add(g)
        mantra, japa = MANTRA[g]
        rows.append(f"- {g.name.title()} ({role}): {mantra} - {japa:,} "
                    "repetitions, or 108 daily")
    try:
        ishta = _devata_for_house(cd, 12)
        palana = _devata_for_house(cd, 9)
        rows.append(f"Ishta Devata: {ishta.title} ({ishta.detail})")
        rows.append(f"Palana Devata: {palana.title} ({palana.detail})")
    except Exception:
        pass
    return f"Syllable: {av['nama_syllable']}", rows


_BUILDERS: Dict[str, Callable] = {
    "life_goals": _life_goals, "dominant_energy": _dominant_energy,
    "career": _career, "wealth": _wealth, "planetary": _planetary,
    "aspects": _aspects, "relationships": _relationships,
    "colors": _colors, "world_sees": _world_sees,
    "hidden_mind": _hidden_mind, "sacred_sounds": _sacred_sounds,
}


def topic(key: str) -> InterpTopic:
    return _TOPIC_BY_KEY[key]


def interpret(cd: ChartData, key: str,
              individual: bool = True) -> Interpretation:
    t = topic(key)
    subtitle, rows = _BUILDERS[key](cd)
    you = "you" if individual else "the chart's subject"
    return Interpretation(t, subtitle, rows, t.intro.format(you=you))


def all_interpretations(cd: ChartData, individual: bool = True
                        ) -> List[Interpretation]:
    return [interpret(cd, t.key, individual) for t in TOPICS]


def report_facts(cd: ChartData, r: Interpretation) -> str:
    """The topic's facts as plain text, for an AI narrative prompt."""
    return "\n".join(
        [f"TOPIC: {r.topic.title}",
         f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
         f"{cd.moon.rasi_name}", "", f"WHAT IT SHOWS: {r.intro}", "",
         "FACTS:"] + r.facts)
