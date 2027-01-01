"""Birth chart reading — nine themed topics from the natal chart.

Each topic looks at one significator, as every mainstream primer does:

    Personality             Lagna (rising sign) and its lord
    True Essence            Moon (the mind)
    External Persona        Sun (the soul and public self)
    Karmic Blueprint        Rahu and Ketu (the nodal axis)
    Bravery & Initiative    Mars
    Thought & Speech        Mercury
    Harmony & Pleasure      Venus
    Optimism & Prosperity   Jupiter
    Limitations & Challenges Saturn

For each body the facts are the sign, whole-sign house from the Lagna,
nakshatra and pada, dignity, retrogression and the houses it rules. The
reading joins the interpreter's standard meanings of planet, sign, house,
nakshatra and dignity (``jhora.interpreter.texts``); nothing is invented
beyond them. ``report_facts`` gives the same facts to the AI narrative.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from jhora.calc import yearly_horoscope as yh
from jhora.charts.chart import ChartData
from jhora.interpreter.texts import (NAKSHATRA_MEANINGS, PLANET_MEANINGS,
                                     RASI_MEANINGS)
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi


@dataclass(frozen=True)
class Topic:
    key: str
    title: str
    bodies: Tuple[Optional[Graha], ...]  # None = the Lagna
    intro: str  # what this significator shows (majority reading)


TOPICS: Tuple[Topic, ...] = (
    Topic("personality", "Personality", (None,),
          "The Lagna (rising sign) is the body and the way {you_meet} the "
          "world: temperament, appearance and the direction of life. Its "
          "lord shows where that energy is spent."),
    Topic("essence", "True Essence", (Graha.MOON,),
          "The Moon is the mind: feelings, moods, what brings comfort and "
          "how {you} respond to life from the inside."),
    Topic("persona", "External Persona", (Graha.SUN,),
          "The Sun is the soul and the public self: confidence, purpose, "
          "authority and how {you} want to be seen."),
    Topic("karmic", "Karmic Blueprint", (Graha.RAHU, Graha.KETU),
          "Rahu and Ketu are the lunar nodes. Rahu shows what {you} hunger "
          "for and must learn in this life; Ketu shows skills already "
          "mastered and where detachment comes easily."),
    Topic("bravery", "Bravery & Initiative", (Graha.MARS,),
          "Mars is energy and courage: drive, competitiveness, physical "
          "vitality and how {you} take action."),
    Topic("speech", "Thought & Speech", (Graha.MERCURY,),
          "Mercury is the intellect: learning, reasoning, communication, "
          "trade and wit."),
    Topic("harmony", "Harmony & Pleasure", (Graha.VENUS,),
          "Venus is love and pleasure: relationships, beauty, art, comfort "
          "and what {you} find delightful."),
    Topic("prosperity", "Optimism & Prosperity", (Graha.JUPITER,),
          "Jupiter is wisdom and grace: teachers, faith, children, wealth "
          "and the areas where life expands."),
    Topic("limits", "Limitations & Challenges", (Graha.SATURN,),
          "Saturn is time and discipline: duty, patience, delays and the "
          "lessons that pay off through steady effort."),
)

_TOPIC_BY_KEY = {t.key: t for t in TOPICS}

DIGNITY_TEXT = {
    "exalted": "exalted: at its strongest, fully able to give its results",
    "moolatrikona": "in its moolatrikona sign: very strong and natural",
    "own": "in its own sign: strong, at home and in control",
    "friend": "in a friend's sign: comfortable and supported",
    "neutral": "in a neutral sign: average expression",
    "enemy": "in an enemy's sign: strained, meeting resistance",
    "debilitated": "debilitated: weak, its results come with struggle "
                   "unless other factors help",
    "node": "a node: it takes on the qualities of its sign lord",
}

# interpreter.texts spells a few nakshatras differently from the enum.
_NAK_ALIASES = {"Asvini": "Ashwini", "Purva Shadha": "Purva Ashadha",
                "Uttara Shadha": "Uttara Ashadha", "Dhanishta": "Dhanishtha"}


def topic(key: str) -> Topic:
    return _TOPIC_BY_KEY[key]


def _nak_meaning(name: str) -> str:
    text = NAKSHATRA_MEANINGS.get(_NAK_ALIASES.get(name, name), "")
    return text.split(": ", 1)[1] if ": " in text else text


def _rasi_meaning(rasi: Rasi) -> str:
    text = RASI_MEANINGS.get(rasi.full_name, "")
    return text.split(": ", 1)[1] if ": " in text else text


# ── results ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Placement:
    """One body (or the Lagna) in the natal chart."""
    name: str  # "Lagna", "Moon", ...
    graha: Optional[Graha]
    sign: Rasi
    degrees: float  # within the sign
    house: int  # whole-sign house from the Lagna (1 for the Lagna)
    nakshatra: str
    pada: int
    dignity: str  # "" for the Lagna
    retrograde: bool
    rules: Tuple[int, ...]  # houses ruled (from the Lagna)

    @property
    def label(self) -> str:
        if self.graha is None:
            return f"Rising Sign: {self.sign.full_name}"
        return f"{self.name} in {self.sign.full_name}"


@dataclass
class Reading:
    topic: Topic
    placements: List[Placement]
    paragraphs: List[str] = field(default_factory=list)
    lagna_lord: Optional[Placement] = None  # Personality topic only

    @property
    def subtitle(self) -> str:
        return "\n".join(p.label for p in self.placements)


# ── building ─────────────────────────────────────────────────────────────

def _house_of(cd: ChartData, rasi: Rasi) -> int:
    return (rasi.value - cd.lagna.rasi.value) % 12 + 1


def _rules(cd: ChartData, g: Optional[Graha]) -> Tuple[int, ...]:
    if g is None or g.is_node:
        return ()
    return yh._owned_houses(g.name.title(), cd.lagna.rasi.value)


def placement(cd: ChartData, g: Optional[Graha]) -> Placement:
    p = cd.lagna if g is None else cd.planets[g]
    return Placement(
        name="Lagna" if g is None else g.name.title(),
        graha=g, sign=p.rasi, degrees=p.degrees_in_rasi,
        house=1 if g is None else _house_of(cd, p.rasi),
        nakshatra=p.nakshatra_name, pada=p.nakshatra_pada,
        dignity="" if g is None else (p.dignity or ""),
        retrograde=False if g is None else bool(p.is_retrograde),
        rules=_rules(cd, g))


def _lord_of(rasi: Rasi) -> Graha:
    lord = rasi.lord
    return lord if isinstance(lord, Graha) else Graha[str(lord).upper()]


def _placement_text(pl: Placement) -> str:
    """One paragraph per body from the standard meanings."""
    sign, house = pl.sign.full_name, pl.house
    if pl.graha is None:
        parts = [f"Rising in {sign} ({_rasi_meaning(pl.sign)})."]
    else:
        parts = [f"{pl.name} signifies {PLANET_MEANINGS[pl.name]}.",
                 f"In {sign} it takes on the sign's colour: "
                 f"{_rasi_meaning(pl.sign)}."]
        parts.append(f"It sits in house {house}, so these themes play out "
                     f"through {yh.HOUSE_THEMES[house]}.")
        if pl.dignity in DIGNITY_TEXT:
            parts.append(f"It is {DIGNITY_TEXT[pl.dignity]}.")
        if pl.retrograde and not pl.graha.is_node:
            parts.append("It is retrograde: its results turn inward, are "
                         "reflected on and often arrive after a second "
                         "attempt.")
        if pl.rules:
            themes = "; ".join(yh.HOUSE_THEMES[h] for h in pl.rules)
            houses = " and ".join(str(h) for h in pl.rules)
            parts.append(f"As lord of house{'s' if len(pl.rules) > 1 else ''}"
                         f" {houses}, it ties them to {themes}.")
    nak = _nak_meaning(pl.nakshatra)
    if nak:
        parts.append(f"The nakshatra is {pl.nakshatra} (pada {pl.pada}): "
                     f"{nak}.")
    return " ".join(parts)


def reading(cd: ChartData, key: str, individual: bool = True) -> Reading:
    """The reading for one topic."""
    t = topic(key)
    you = "you" if individual else "the chart's subject"
    placements = [placement(cd, g) for g in t.bodies]
    intro = t.intro.format(you=you,
                           you_meet="you meet" if individual
                           else "this chart meets")
    paragraphs = [intro] + [_placement_text(p) for p in placements]
    lord = None
    if key == "personality":
        lord_g = _lord_of(cd.lagna.rasi)
        lord = placement(cd, lord_g)
        paragraphs.append(
            f"The Lagna lord is {lord.name}, placed in "
            f"{lord.sign.full_name} in house {lord.house}: life's energy "
            f"goes toward {yh.HOUSE_THEMES[lord.house]}."
            + (f" {lord.name} is {DIGNITY_TEXT[lord.dignity]}."
               if lord.dignity in DIGNITY_TEXT else ""))
    if key == "karmic" and len(placements) == 2:
        r, k = placements
        paragraphs.append(
            f"The axis runs from house {r.house} (Rahu: growth through "
            f"{yh.HOUSE_THEMES[r.house]}) to house {k.house} (Ketu: ease "
            f"and detachment in {yh.HOUSE_THEMES[k.house]}).")
    return Reading(t, placements, paragraphs, lord)


def all_readings(cd: ChartData, individual: bool = True) -> List[Reading]:
    return [reading(cd, t.key, individual) for t in TOPICS]


def report_facts(cd: ChartData, r: Reading) -> str:
    """The topic's facts as plain text, for an AI narrative prompt."""
    lines = [f"TOPIC: {r.topic.title}",
             f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
             f"{cd.moon.rasi_name}", "", "PLACEMENTS:"]
    for p in r.placements + ([r.lagna_lord] if r.lagna_lord else []):
        bits = [f"{p.sign.full_name} {p.degrees:.1f}°",
                f"house {p.house} from Lagna ({yh.HOUSE_THEMES[p.house]})",
                f"nakshatra {p.nakshatra} pada {p.pada}"]
        if p.dignity:
            bits.append(f"dignity {p.dignity}")
        if p.retrograde and p.graha and not p.graha.is_node:
            bits.append("retrograde")
        if p.rules:
            bits.append("rules houses " + ", ".join(map(str, p.rules)))
        role = " (Lagna lord)" if p is r.lagna_lord else ""
        lines.append(f"- {p.name}{role}: " + "; ".join(bits))
    lines += ["", "STANDARD MEANINGS (engine):"]
    lines += [f"- {para}" for para in r.paragraphs]
    return "\n".join(lines)
