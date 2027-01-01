"""Yearly horoscope — a calendar-year forecast from the natal chart.

Built only from standard, majority-use techniques already in the engine:

* **Vimshottari dasa**: the Mahadasha and Antardasha periods running in
  the year, with the natal house each lord occupies and rules (counted
  from the Lagna).
* **Gochara of the slow planets** (Jupiter, Saturn, Rahu, Ketu): every
  sign they occupy during the year, the house from the natal Moon and
  from the Lagna, whether that house is favourable (Phaladeepika ch. 26;
  Rahu/Ketu 3, 6, 11 like Saturn), and the Sarvashtakavarga bindus of
  the sign (28+ is the usual "strong sign" mark).
* **Saturn from the Moon**: Sade Sati (12th, 1st, 2nd), Kantaka (4th,
  7th, 10th) and Ashtama (8th) Shani intervals that touch the year.
* **Varshaphal (Tajaka)**: the solar return (Varsha Pravesh) falling in
  the year and the Muntha sign and house (Tajaka Neelakanthi: houses 9,
  10, 11 best; 1, 2, 3, 5 good; 4, 6, 7, 8, 12 adverse).
* **Month by month**: the transits of the Sun, Mars, Jupiter, Saturn and
  Rahu from the natal Moon at mid-month. 3+ favourable is a good month,
  1-2 mixed, none challenging. This is a summary count, not a classical
  rule, and the report says so.

All longitudes are sidereal in the chart's ayanamsa; Rahu follows the
chart's mean/true node setting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Callable, Dict, List, Optional, Tuple

from jhora.calc.gochara import GOCHARA_GOOD, saturn_phase_timeline
from jhora.charts.chart import ChartBuilder, ChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi


# ── Reference tables ─────────────────────────────────────────────────────

#: Short house significations (BPHS bhava adhyayas, as summarised in
#: every mainstream primer).
HOUSE_THEMES = {
    1: "self, health and vitality",
    2: "money, family and speech",
    3: "courage, siblings, short trips and skills",
    4: "home, mother, property and peace of mind",
    5: "children, creativity, study and romance",
    6: "work, health issues, debts and rivals",
    7: "partner, marriage and business dealings",
    8: "sudden change, research and shared resources",
    9: "luck, teachers, faith and long journeys",
    10: "career, status and public life",
    11: "gains, income, friends and wishes",
    12: "expenses, rest, foreign lands and letting go",
}

#: Rahu and Ketu are judged favourable in 3, 6, 11 from the Moon.
TRANSIT_GOOD: Dict[Graha, Tuple[int, ...]] = {
    **GOCHARA_GOOD,
    Graha.RAHU: (3, 6, 11),
    Graha.KETU: (3, 6, 11),
}

MUNTHA_BEST = (9, 10, 11)
MUNTHA_GOOD = (1, 2, 3, 5)
SAV_STRONG = 28  # Sarvashtakavarga bindus for a strong sign

SLOW_PLANETS = (Graha.JUPITER, Graha.SATURN, Graha.RAHU, Graha.KETU)
MONTH_PLANETS = (Graha.SUN, Graha.MARS, Graha.JUPITER, Graha.SATURN,
                 Graha.RAHU)

_SE_ID = {Graha.SUN: 0, Graha.MOON: 1, Graha.MERCURY: 2, Graha.VENUS: 3,
          Graha.MARS: 4, Graha.JUPITER: 5, Graha.SATURN: 6}


class MonthRating(Enum):
    GOOD = "Good"
    MIXED = "Mixed"
    CHALLENGING = "Challenging"


# ── Results ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DasaSpan:
    level: str  # "Mahadasha" | "Antardasha"
    lord: str
    start: date
    end: date
    house: Optional[int]  # natal house (from Lagna) the lord occupies
    rules: Tuple[int, ...]  # houses it owns (from Lagna); () for nodes

    @property
    def themes(self) -> str:
        houses = ([self.house] if self.house else []) + [
            h for h in self.rules if h != self.house]
        return "; ".join(HOUSE_THEMES[h] for h in houses)


@dataclass(frozen=True)
class SignSpell:
    """One stretch of a planet in one sign, clipped to the year."""
    planet: Graha
    sign: Rasi
    start: date
    end: date
    house_from_moon: int
    house_from_lagna: int
    favourable: bool
    sav: int
    retrograde: bool  # retrograde at the start of the spell
    start_in_year: bool = True  # False: it began before 1 January
    end_in_year: bool = True  # False: it continues after 31 December

    @property
    def strong_sign(self) -> bool:
        return self.sav >= SAV_STRONG


@dataclass(frozen=True)
class SaturnPhase:
    kind: str  # Sade Sati | Kantaka Shani | Ashtama Shani
    phase: str
    start: date
    end: date


@dataclass(frozen=True)
class MonthOutlook:
    month: int
    rating: MonthRating
    good: Tuple[Tuple[Graha, int], ...]  # (planet, house from Moon)
    hard: Tuple[Tuple[Graha, int], ...]
    sun_house: int  # Sun's house from the Moon at mid-month

    @property
    def name(self) -> str:
        return date(2000, self.month, 1).strftime("%B")

    @property
    def focus(self) -> str:
        return HOUSE_THEMES[self.sun_house]


@dataclass(frozen=True)
class Varshaphal:
    pravesh_local: datetime
    age: int  # completed years at the return
    muntha_sign: Rasi
    muntha_house: int

    @property
    def muntha_grade(self) -> str:
        if self.muntha_house in MUNTHA_BEST:
            return "very favourable"
        if self.muntha_house in MUNTHA_GOOD:
            return "favourable"
        return "challenging"


@dataclass
class YearlyReport:
    year: int
    moon_sign: Rasi
    lagna_sign: Rasi
    dasas: List[DasaSpan]
    spells: List[SignSpell]
    saturn_phases: List[SaturnPhase]
    months: List[MonthOutlook]
    varshaphal: Optional[Varshaphal]
    highlights: List[str] = field(default_factory=list)

    def spells_for(self, planet: Graha) -> List[SignSpell]:
        return [s for s in self.spells if s.planet is planet]

    @property
    def mahadashas(self) -> List[DasaSpan]:
        return [d for d in self.dasas if d.level == "Mahadasha"]

    @property
    def antardashas(self) -> List[DasaSpan]:
        return [d for d in self.dasas if d.level == "Antardasha"]


# ── Helpers ──────────────────────────────────────────────────────────────

def _house(sign: int, ref: int) -> int:
    return (sign - ref) % 12 + 1


def _engine(cd: ChartData):
    from jhora.ephemeris.swe import SweEngine
    se = SweEngine()
    try:
        se.set_sidereal_mode(cd.ayanamsa_name or "lahiri")
    except ValueError:
        se.set_sidereal_mode("lahiri")
    se.set_use_true_nodes(getattr(cd, "node_mode", "mean") == "true")
    return se


def _position_fn(cd: ChartData) -> Callable[[Graha, float],
                                            Tuple[float, bool]]:
    """(planet, jd) -> (sidereal longitude, retrograde)."""
    import swisseph as swe
    se = _engine(cd)
    node_id = swe.TRUE_NODE if getattr(cd, "node_mode", "mean") == "true" \
        else swe.MEAN_NODE

    def pos(g: Graha, jd: float) -> Tuple[float, bool]:
        if g in (Graha.RAHU, Graha.KETU):
            p = se.calc_planet(node_id, jd)
            lon = p.longitude if g is Graha.RAHU else p.longitude + 180.0
            return lon % 360.0, True  # the nodes move backwards
        p = se.calc_planet(_SE_ID[g], jd)
        return p.longitude % 360.0, p.is_retrograde
    return pos


def _jd(d: date, se=None) -> float:
    from jhora.ephemeris.swe import SweEngine
    return (se or SweEngine()).julday(d.year, d.month, d.day, 12.0)


def _sign_spells(cd: ChartData, pos, planet: Graha, year: int,
                 sav: List[int]) -> List[SignSpell]:
    """Daily scan of the planet's sign through the year."""
    start, end = date(year, 1, 1), date(year, 12, 31)
    moon = cd.planets[Graha.MOON].rasi.value
    lagna = cd.lagna.rasi.value
    days = []
    d = start
    while d <= end:
        lon, retro = pos(planet, _jd(d))
        days.append((d, int(lon // 30) % 12, retro))
        d += timedelta(days=1)
    spells: List[SignSpell] = []
    i = 0
    while i < len(days):
        j = i
        while j + 1 < len(days) and days[j + 1][1] == days[i][1]:
            j += 1
        sign = days[i][1]
        hm = _house(sign, moon)
        spells.append(SignSpell(
            planet=planet, sign=Rasi(sign), start=days[i][0],
            end=days[j][0], house_from_moon=hm,
            house_from_lagna=_house(sign, lagna),
            favourable=hm in TRANSIT_GOOD[planet], sav=sav[sign],
            retrograde=days[i][2], start_in_year=i > 0,
            end_in_year=j < len(days) - 1))
        i = j + 1
    return spells


def _owned_houses(lord: str, lagna: int) -> Tuple[int, ...]:
    houses = [_house(r.value, lagna) for r in Rasi
              if getattr(r.lord, "name", str(r.lord)).upper() == lord.upper()]
    return tuple(sorted(houses))


def _dasa_spans(cd: ChartData, year: int) -> List[DasaSpan]:
    from jhora.dasas.vimsottari import VimsottariDasa
    chart_dict = {"planets": {g.value: {"longitude": p.longitude}
                              for g, p in cd.planets.items()},
                  "lagna_lon": cd.ascendant}
    mds = VimsottariDasa().compute(cd.julian_day, chart_dict)
    y0, y1 = datetime(year, 1, 1), datetime(year + 1, 1, 1)
    lagna = cd.lagna.rasi.value
    house_of = {g.name.upper(): _house(p.rasi.value, lagna)
                for g, p in cd.planets.items()}

    def span(level: str, p) -> DasaSpan:
        lord = p.lord_name
        return DasaSpan(level, lord, p.start_date.date(),
                        p.end_date.date(), house_of.get(lord.upper()),
                        _owned_houses(lord, lagna))

    out: List[DasaSpan] = []
    for md in mds:
        if md.end_date <= y0 or md.start_date >= y1:
            continue
        out.append(span("Mahadasha", md))
        for ad in md.sub_periods or []:
            if ad.end_date > y0 and ad.start_date < y1:
                out.append(span("Antardasha", ad))
    return out


def _saturn_phases(cd: ChartData, year: int) -> List[SaturnPhase]:
    moon = cd.planets[Graha.MOON].rasi.value
    # Look two and a half years either side so clipped spans show their
    # true start and end dates.
    phases = saturn_phase_timeline(
        moon, cd.ayanamsa_name or "lahiri",
        date(year - 3, 1, 1), date(year + 3, 12, 31))
    y0, y1 = date(year, 1, 1), date(year, 12, 31)
    return [SaturnPhase(p.kind, p.phase, p.start, p.end)
            for p in phases if p.end >= y0 and p.start <= y1]


def _varshaphal(cd: ChartData, year: int) -> Optional[Varshaphal]:
    from jhora.calc.tajaka import build_tajaka_chart
    from jhora.ephemeris.swe import SweEngine
    if year <= cd.birth_date.year:
        return None
    se = SweEngine()
    try:
        se.set_sidereal_mode(cd.ayanamsa_name or "lahiri")
    except ValueError:
        pass
    tajaka = build_tajaka_chart(se, ChartBuilder(), cd, year)
    y, m, d, h = se.revjul(tajaka.varsha_pravesh_jd)
    utc = datetime(int(y), int(m), int(d)) + timedelta(hours=h)
    east = -ChartBuilder._parse_tz(cd.timezone, utc)
    lagna = cd.lagna.rasi.value
    return Varshaphal(
        pravesh_local=utc + timedelta(hours=east),
        age=year - cd.birth_date.year,
        muntha_sign=Rasi(tajaka.muntha_sign),
        muntha_house=_house(tajaka.muntha_sign, lagna))


def _months(cd: ChartData, pos, year: int) -> List[MonthOutlook]:
    moon = cd.planets[Graha.MOON].rasi.value
    out = []
    for month in range(1, 13):
        jd = _jd(date(year, month, 15))
        good, hard = [], []
        sun_house = 1
        for g in MONTH_PLANETS:
            lon = pos(g, jd)[0]
            h = _house(int(lon // 30) % 12, moon)
            if g is Graha.SUN:
                sun_house = h
            (good if h in TRANSIT_GOOD[g] else hard).append((g, h))
        n = len(good)
        rating = (MonthRating.GOOD if n >= 3 else
                  MonthRating.MIXED if n >= 1 else MonthRating.CHALLENGING)
        out.append(MonthOutlook(month, rating, tuple(good), tuple(hard),
                                sun_house))
    return out


def _fmt(d: date) -> str:
    return d.strftime("%d %b")


def _highlights(r: YearlyReport) -> List[str]:
    lines: List[str] = []
    md = r.mahadashas
    ads = r.antardashas
    if md:
        lines.append(
            f"{' → '.join(m.lord for m in md)} Mahadasha"
            + (f", with {', '.join(a.lord for a in ads)} Antardasha"
               if ads else "") + ".")
    for g in (Graha.JUPITER, Graha.SATURN):
        spells = r.spells_for(g)
        good = [s for s in spells if s.favourable]
        name = g.name.title()
        if good and len(good) == len(spells):
            lines.append(f"{name} is favourable from your Moon all year "
                         f"({', '.join(s.sign.full_name for s in spells)}).")
        elif good:
            windows = ", ".join(f"{_fmt(s.start)}–{_fmt(s.end)}"
                                for s in good)
            lines.append(f"{name} is favourable from your Moon during "
                         f"{windows}.")
        else:
            lines.append(f"{name} is not in a favourable house from your "
                         "Moon this year; lean on steady effort.")
    for p in r.saturn_phases:
        lines.append(f"{p.kind}, Saturn {p.phase}: {p.start:%b %Y}"
                     f" – {p.end:%b %Y}.")
    good_months = [m.name for m in r.months
                   if m.rating is MonthRating.GOOD]
    if good_months:
        lines.append(f"Best months: {', '.join(good_months)}.")
    hard_months = [m.name for m in r.months
                   if m.rating is MonthRating.CHALLENGING]
    if hard_months:
        lines.append(f"Go carefully in: {', '.join(hard_months)}.")
    if r.varshaphal:
        v = r.varshaphal
        lines.append(f"Solar return on {v.pravesh_local:%d %b %H:%M}; "
                     f"Muntha in house {v.muntha_house} "
                     f"({v.muntha_grade}).")
    return lines


# ── Public API ───────────────────────────────────────────────────────────

def yearly_report(cd: ChartData, year: int) -> YearlyReport:
    """The calendar-year forecast for ``year``."""
    from jhora.calc.ashtakavarga import sarva_ashtakavarga
    pos = _position_fn(cd)
    sav = sarva_ashtakavarga(cd)
    spells: List[SignSpell] = []
    for g in SLOW_PLANETS:
        spells.extend(_sign_spells(cd, pos, g, year, sav))
    report = YearlyReport(
        year=year,
        moon_sign=cd.planets[Graha.MOON].rasi,
        lagna_sign=cd.lagna.rasi,
        dasas=_dasa_spans(cd, year),
        spells=spells,
        saturn_phases=_saturn_phases(cd, year),
        months=_months(cd, pos, year),
        varshaphal=_varshaphal(cd, year),
    )
    report.highlights = _highlights(report)
    return report


def report_facts(r: YearlyReport) -> str:
    """The report as plain-text facts, for an AI narrative prompt."""
    def d(x: date) -> str:
        return x.strftime("%Y-%m-%d")

    lines = [f"YEAR: {r.year} (calendar year, 1 January - 31 December)",
             f"Natal Moon sign: {r.moon_sign.full_name}; natal Lagna: "
             f"{r.lagna_sign.full_name}", "", "DASA PERIODS (Vimshottari):"]
    for x in r.dasas:
        where = f"natal house {x.house}" if x.house else "no house"
        rules = (f", rules houses {', '.join(map(str, x.rules))}"
                 if x.rules else "")
        lines.append(f"- {x.level} {x.lord}: {d(x.start)} to {d(x.end)} "
                     f"({where}{rules}; themes: {x.themes})")
    lines += ["", "SLOW TRANSITS (sidereal sign, house from natal Moon / "
              "from Lagna, verdict, Sarvashtakavarga bindus):"]
    for s in r.spells:
        start = d(s.start) if s.start_in_year else f"before {d(s.start)}"
        end = d(s.end) if s.end_in_year else f"after {d(s.end)}"
        retro = ", retrograde" if s.retrograde and not s.planet.is_node \
            else ""
        lines.append(
            f"- {s.planet.name.title()} transits {s.sign.full_name} "
            f"{start} to {end}{retro}: house {s.house_from_moon} from Moon "
            f"({'favourable' if s.favourable else 'unfavourable'}), house "
            f"{s.house_from_lagna} from Lagna "
            f"({HOUSE_THEMES[s.house_from_lagna]}), SAV {s.sav}"
            f"{' (strong sign)' if s.strong_sign else ''}")
    if r.saturn_phases:
        lines += ["", "SATURN FROM THE MOON:"]
        lines += [f"- {p.kind}, Saturn {p.phase}: {d(p.start)} to "
                  f"{d(p.end)}" for p in r.saturn_phases]
    if r.varshaphal:
        v = r.varshaphal
        lines += ["", "VARSHAPHAL (Tajaka):",
                  f"- Solar return {v.pravesh_local:%Y-%m-%d %H:%M} local; "
                  f"year {v.age + 1} begins",
                  f"- Muntha in {v.muntha_sign.full_name}, house "
                  f"{v.muntha_house} from Lagna ({v.muntha_grade}; "
                  f"{HOUSE_THEMES[v.muntha_house]})"]
    lines += ["", "MONTHS (mid-month transits of Sun, Mars, Jupiter, Saturn, "
              "Rahu from the natal Moon; house numbers from the Moon):"]
    for m in r.months:
        good = ", ".join(f"{g.name.title()} {h}" for g, h in m.good) or "none"
        hard = ", ".join(f"{g.name.title()} {h}" for g, h in m.hard) or "none"
        lines.append(f"- {m.name}: {m.rating.value}; supportive: {good}; "
                     f"difficult: {hard}; Sun's focus: {m.focus}")
    return "\n".join(lines)
