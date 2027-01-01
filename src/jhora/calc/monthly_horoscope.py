"""Monthly horoscope — one calendar month from the natal chart.

Uses the same majority-use techniques as the yearly report, one level
finer:

* **Vimshottari dasa** down to the Pratyantardasha running in the month.
* **Gochara from the natal Moon** for the Sun, Mars, Mercury, Jupiter,
  Venus, Saturn, Rahu and Ketu: where each stands as the month opens,
  every sign change (ingress) and retrograde/direct station during it,
  with the house from the Moon and Lagna and the favourable verdict
  (Phaladeepika ch. 26; Rahu/Ketu 3, 6, 11).
* **Lunations**: the Full and New Moon dates, with the house from the
  natal Moon they fall in.
* **Day by day**: every day's Green / Amber / Red rating from the Daily
  Planner (Tara Bala + Chandra Bala at local sunrise).
* **Month outlook**: the yearly report's rating for the month (Sun, Mars,
  Jupiter, Saturn, Rahu at mid-month).

Dates are calendar dates from a daily scan at 12:00 UT, so an ingress
near midnight can show a day off from a minute-exact ephemeris.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Callable, List, Optional

from jhora.calc import daily_planner as dp
from jhora.calc import yearly_horoscope as yh
from jhora.charts.chart import ChartBuilder, ChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi

PLANETS = (Graha.SUN, Graha.MARS, Graha.MERCURY, Graha.JUPITER,
           Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU)
_STATIONARY = (Graha.MARS, Graha.MERCURY, Graha.JUPITER, Graha.VENUS,
               Graha.SATURN)


@dataclass(frozen=True)
class Placement:
    """Where a planet stands: at the month's start or after an ingress."""
    planet: Graha
    sign: Rasi
    house_from_moon: int
    house_from_lagna: int
    favourable: bool
    retrograde: bool
    day: date  # the month's first day, or the ingress date

    @property
    def theme(self) -> str:
        return yh.HOUSE_THEMES[self.house_from_lagna]


@dataclass(frozen=True)
class Station:
    planet: Graha
    day: date
    direction: str  # "retrograde" | "direct"
    sign: Rasi


@dataclass(frozen=True)
class Lunation:
    kind: str  # "Full Moon" | "New Moon"
    day: date
    sign: Rasi  # the Moon's sign
    house_from_moon: int


@dataclass
class MonthlyReport:
    year: int
    month: int
    moon_sign: Rasi
    lagna_sign: Rasi
    outlook: yh.MonthOutlook
    dasas: List[yh.DasaSpan]
    placements: List[Placement]  # at the start of the month
    ingresses: List[Placement]
    stations: List[Station]
    lunations: List[Lunation]
    days: List[dp.DayRatingInfo]
    place: str = ""
    highlights: List[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return date(self.year, self.month, 1).strftime("%B %Y")

    @property
    def best_days(self) -> List[date]:
        return [d.day for d in self.days if d.rating is dp.DayRating.GREEN]

    @property
    def careful_days(self) -> List[date]:
        return [d.day for d in self.days if d.rating is dp.DayRating.RED]

    def count(self, rating: dp.DayRating) -> int:
        return sum(1 for d in self.days if d.rating is rating)


# ── helpers ──────────────────────────────────────────────────────────────

def _placement(cd: ChartData, g: Graha, lon: float, retro: bool,
               day: date) -> Placement:
    sign = int(lon // 30) % 12
    hm = yh._house(sign, cd.planets[Graha.MOON].rasi.value)
    return Placement(g, Rasi(sign), hm,
                     yh._house(sign, cd.lagna.rasi.value),
                     hm in yh.TRANSIT_GOOD[g], retro, day)


def _speed_fn(cd: ChartData):
    se = yh._engine(cd)

    def speed(g: Graha, jd: float) -> float:
        return se.calc_planet(yh._SE_ID[g], jd).speed
    return speed


def _month_days(year: int, month: int) -> List[date]:
    n = calendar.monthrange(year, month)[1]
    return [date(year, month, d) for d in range(1, n + 1)]


def _dasas(cd: ChartData, year: int, month: int) -> List[yh.DasaSpan]:
    from jhora.dasas.vimsottari import VimsottariDasa
    chart_dict = {"planets": {g.value: {"longitude": p.longitude}
                              for g, p in cd.planets.items()},
                  "lagna_lon": cd.ascendant}
    mds = VimsottariDasa().compute(cd.julian_day, chart_dict)
    m0 = datetime(year, month, 1)
    m1 = datetime(year + (month == 12), month % 12 + 1, 1)
    lagna = cd.lagna.rasi.value
    house_of = {g.name.upper(): yh._house(p.rasi.value, lagna)
                for g, p in cd.planets.items()}

    def span(level, p):
        return yh.DasaSpan(level, p.lord_name, p.start_date.date(),
                           p.end_date.date(),
                           house_of.get(p.lord_name.upper()),
                           yh._owned_houses(p.lord_name, lagna))

    def overlaps(p):
        return p.end_date > m0 and p.start_date < m1

    out: List[yh.DasaSpan] = []
    for md in filter(overlaps, mds):
        out.append(span("Mahadasha", md))
        for ad in filter(overlaps, md.sub_periods or []):
            out.append(span("Antardasha", ad))
            for pd in filter(overlaps, ad.sub_periods or []):
                out.append(span("Pratyantardasha", pd))
    return out


def _lunations(cd: ChartData, pos, days: List[date],
               east_for: Callable[[date], float]) -> List[Lunation]:
    """Full / New Moon: the Moon-Sun elongation crossing 180° / 0°."""
    from jhora.ephemeris.swe import SweEngine
    se = SweEngine()
    moon_natal = cd.planets[Graha.MOON].rasi.value
    scan = [days[0] - timedelta(days=1)] + days
    jds = [yh._jd(d, se) for d in scan]
    elong = [(se.calc_planet(1, jd).longitude - pos(Graha.SUN, jd)[0])
             % 360.0 for jd in jds]
    out: List[Lunation] = []
    for i in range(1, len(jds)):
        e0, e1 = elong[i - 1], elong[i]
        for target, kind in ((180.0, "Full Moon"), (360.0, "New Moon")):
            a, b = e0, e1 if e1 >= e0 else e1 + 360.0
            t = target if target >= a else target + 360.0
            if a < t <= b:
                jd = jds[i - 1] + (t - a) / (b - a)
                y, mth, d, h = se.revjul(jd)
                utc = datetime(int(y), int(mth), int(d)) + timedelta(hours=h)
                local = (utc + timedelta(hours=east_for(utc.date()))).date()
                if days[0] <= local <= days[-1]:
                    sign = int(se.calc_planet(1, jd).longitude // 30) % 12
                    out.append(Lunation(kind, local, Rasi(sign),
                                        yh._house(sign, moon_natal)))
    return out


def _fmt(d: date) -> str:
    return f"{d.day} {d:%b}"


def _day_list(ds: List[date]) -> str:
    return ", ".join(_fmt(d) for d in ds)


def _highlights(r: MonthlyReport) -> List[str]:
    lines = [f"{r.outlook.rating.value} month overall; the Sun lights up "
             f"{r.outlook.focus} (house {r.outlook.sun_house} from your "
             "Moon)."]
    chain = [d for d in r.dasas if d.level != "Pratyantardasha"]
    pds = [d for d in r.dasas if d.level == "Pratyantardasha"]
    if chain:
        lines.append("Dasa: " + " – ".join(d.lord for d in chain)
                     + (f", Pratyantardasha {', '.join(p.lord for p in pds)}"
                        if pds else "") + ".")
    for p in pds[1:]:
        lines.append(f"{p.lord} Pratyantardasha begins {_fmt(p.start)}.")
    for i in r.ingresses:
        verdict = "favourable" if i.favourable else "difficult"
        lines.append(f"{i.planet.name.title()} enters {i.sign.full_name} "
                     f"on {_fmt(i.day)} (house {i.house_from_moon} from "
                     f"your Moon, {verdict}).")
    for s in r.stations:
        lines.append(f"{s.planet.name.title()} turns {s.direction} in "
                     f"{s.sign.full_name} on {_fmt(s.day)}.")
    for ln in r.lunations:
        lines.append(f"{ln.kind} on {_fmt(ln.day)} in {ln.sign.full_name} "
                     f"(house {ln.house_from_moon} from your Moon).")
    if r.best_days:
        lines.append(f"Best days: {_day_list(r.best_days)}.")
    if r.careful_days:
        lines.append(f"Go carefully: {_day_list(r.careful_days)}.")
    return lines


# ── public API ───────────────────────────────────────────────────────────

def monthly_report(cd: ChartData, year: int, month: int,
                   lat: Optional[float] = None, lon: Optional[float] = None,
                   tz: Optional[str] = None,
                   place: str = "") -> MonthlyReport:
    """The forecast for ``month`` of ``year``.

    Day ratings and lunation dates use local time at ``lat``/``lon``/``tz``
    (default: the birth place and timezone).
    """
    lat = cd.latitude if lat is None else lat
    lon = cd.longitude if lon is None else lon
    tz_text = cd.timezone if tz is None else tz

    def east_for(d: date) -> float:
        return -ChartBuilder._parse_tz(
            tz_text, datetime(d.year, d.month, d.day, 12))

    pos = yh._position_fn(cd)
    speed = _speed_fn(cd)
    days = _month_days(year, month)
    prev = days[0] - timedelta(days=1)

    placements, ingresses, stations = [], [], []
    for g in PLANETS:
        last_sign = last_speed = None
        for d in [prev] + days:
            jd = yh._jd(d)
            lon_g, retro = pos(g, jd)
            sign = int(lon_g // 30) % 12
            spd = speed(g, jd) if g in _STATIONARY else None
            if d == days[0]:
                placements.append(_placement(cd, g, lon_g, retro, d))
            if d != prev:
                if last_sign is not None and sign != last_sign:
                    ingresses.append(_placement(cd, g, lon_g, retro, d))
                if (spd is not None and last_speed is not None
                        and (spd < 0) != (last_speed < 0)):
                    stations.append(Station(
                        g, d, "retrograde" if spd < 0 else "direct",
                        Rasi(sign)))
            last_sign, last_speed = sign, spd
    ingresses.sort(key=lambda p: (p.day, PLANETS.index(p.planet)))
    stations.sort(key=lambda s: s.day)

    moon_lon = cd.planets[Graha.MOON].longitude
    day_infos = [dp.rate_day(d, moon_lon, lat, lon, east_for(d))
                 for d in days]

    report = MonthlyReport(
        year=year, month=month,
        moon_sign=cd.planets[Graha.MOON].rasi,
        lagna_sign=cd.lagna.rasi,
        outlook=yh._months(cd, pos, year)[month - 1],
        dasas=_dasas(cd, year, month),
        placements=placements, ingresses=ingresses, stations=stations,
        lunations=_lunations(cd, pos, days, east_for),
        days=day_infos, place=place)
    report.highlights = _highlights(report)
    return report


def report_facts(r: MonthlyReport) -> str:
    """The report as plain-text facts, for an AI narrative prompt."""
    def d(x: date) -> str:
        return x.strftime("%Y-%m-%d")

    lines = [f"MONTH: {r.name}",
             f"Natal Moon sign: {r.moon_sign.full_name}; natal Lagna: "
             f"{r.lagna_sign.full_name}",
             f"Month outlook: {r.outlook.rating.value}; the Sun is in house "
             f"{r.outlook.sun_house} from the Moon (focus: "
             f"{r.outlook.focus})", "", "DASA PERIODS (Vimshottari):"]
    for x in r.dasas:
        where = f"natal house {x.house}" if x.house else "no house"
        rules = (f", rules houses {', '.join(map(str, x.rules))}"
                 if x.rules else "")
        lines.append(f"- {x.level} {x.lord}: {d(x.start)} to {d(x.end)} "
                     f"({where}{rules}; themes: {x.themes})")
    lines += ["", "PLANETS AS THE MONTH OPENS (sign, house from Moon / "
              "from Lagna, verdict):"]
    for p in r.placements:
        retro = ", retrograde" if p.retrograde and not p.planet.is_node \
            else ""
        lines.append(f"- {p.planet.name.title()} in {p.sign.full_name}"
                     f"{retro}: house {p.house_from_moon} from Moon "
                     f"({'favourable' if p.favourable else 'unfavourable'}),"
                     f" house {p.house_from_lagna} from Lagna ({p.theme})")
    if r.ingresses or r.stations:
        lines += ["", "CHANGES DURING THE MONTH:"]
        for p in r.ingresses:
            lines.append(
                f"- {d(p.day)}: {p.planet.name.title()} enters "
                f"{p.sign.full_name}, house {p.house_from_moon} from Moon "
                f"({'favourable' if p.favourable else 'unfavourable'}), "
                f"house {p.house_from_lagna} from Lagna ({p.theme})")
        for s in r.stations:
            lines.append(f"- {d(s.day)}: {s.planet.name.title()} turns "
                         f"{s.direction} in {s.sign.full_name}")
    if r.lunations:
        lines += ["", "LUNATIONS:"]
        lines += [f"- {d(x.day)}: {x.kind} in {x.sign.full_name}, house "
                  f"{x.house_from_moon} from Moon" for x in r.lunations]
    lines += ["", "DAY RATINGS (Tara Bala + Chandra Bala at sunrise):",
              f"- Green (good): {', '.join(d(x) for x in r.best_days) or 'none'}",
              f"- Red (go carefully): "
              f"{', '.join(d(x) for x in r.careful_days) or 'none'}",
              "- Every other day is Amber (mixed)"]
    return "\n".join(lines)
