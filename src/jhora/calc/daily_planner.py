"""Daily planner — a personal Green / Amber / Red rating for each day.

The rating uses the two standard personal muhurta checks (Muhurta
Chintamani; Raman, *Muhurtha*; every mainstream panchang):

* **Tara Bala**: count from the natal Moon's nakshatra (Janma
  nakshatra) to the day's nakshatra. Sampat, Kshema, Sadhaka, Mitra and
  Parama Mitra are good. Vipat, Pratyari and Nidhana are bad. Janma is
  mixed.
* **Chandra Bala**: the house of the day's Moon counted from the natal
  Moon sign (Janma rashi). Houses 1, 3, 6, 7, 10 and 11 are good; 2, 5
  and 9 middling; 4, 8 and 12 bad.

The day's Moon is taken at local sunrise, the panchang convention also
used by :func:`jhora.calc.muhurta.compute_adjuncts`. Each check scores
+1 (good), 0 (mixed) or -1 (bad):

    total  2      → GREEN  (both strengths support the day)
    total  0..1   → AMBER  (mixed: routine work fine, avoid big starts)
    total -1..-2  → RED    (weak: postpone important beginnings)

So one good and one bad check is Amber, and a bad check is only Red
when the other check isn't good either.

The nakshatra's muhurta class (Dhruva, Chara, Ugra, Mishra, Kshipra,
Mridu, Tikshna) says what kind of work the day's star favours.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as Date, datetime, timedelta
from enum import Enum
from typing import List, Optional, Tuple

from jhora.calc import muhurta as _m
from jhora.calc.muhurta import ChandraBala, Tara
from jhora.types.nakshatra import Nakshatra
from jhora.types.rasi import Rasi


class DayRating(Enum):
    GREEN = "Green"
    AMBER = "Amber"
    RED = "Red"

    @property
    def summary(self) -> str:
        return _RATING_SUMMARY[self]


_RATING_SUMMARY = {
    DayRating.GREEN: "Good day: the Moon supports you. A good time to "
                     "start things that matter.",
    DayRating.AMBER: "Mixed day: fine for routine work. Go carefully with "
                     "big decisions and new starts.",
    DayRating.RED: "Weak day: the Moon is against you. Postpone important "
                   "starts and keep to familiar work.",
}


# ── Nakshatra muhurta classes (Muhurta Chintamani, Nakshatra Prakarana) ──

NAKSHATRA_CLASS = {
    # Dhruva (fixed)
    Nakshatra.ROHINI: "Dhruva", Nakshatra.UTTARA_PHALGUNI: "Dhruva",
    Nakshatra.UTTARA_SHADHA: "Dhruva", Nakshatra.UTTARA_BHADRAPADA: "Dhruva",
    # Chara (movable)
    Nakshatra.PUNARVASU: "Chara", Nakshatra.SWATI: "Chara",
    Nakshatra.SHRAVANA: "Chara", Nakshatra.DHANISHTA: "Chara",
    Nakshatra.SHATABHISHA: "Chara",
    # Ugra (fierce)
    Nakshatra.BHARANI: "Ugra", Nakshatra.MAGHA: "Ugra",
    Nakshatra.PURVA_PHALGUNI: "Ugra", Nakshatra.PURVA_SHADHA: "Ugra",
    Nakshatra.PURVA_BHADRAPADA: "Ugra",
    # Mishra (mixed)
    Nakshatra.KRITTIKA: "Mishra", Nakshatra.VISHAKHA: "Mishra",
    # Kshipra (swift / light)
    Nakshatra.ASVINI: "Kshipra", Nakshatra.PUSHYA: "Kshipra",
    Nakshatra.HASTA: "Kshipra",
    # Mridu (soft)
    Nakshatra.MRIGASHIRA: "Mridu", Nakshatra.CHITRA: "Mridu",
    Nakshatra.ANURADHA: "Mridu", Nakshatra.REVATI: "Mridu",
    # Tikshna (sharp)
    Nakshatra.ARDRA: "Tikshna", Nakshatra.ASHLESHA: "Tikshna",
    Nakshatra.JYESHTHA: "Tikshna", Nakshatra.MULA: "Tikshna",
}

CLASS_GUIDANCE = {
    "Dhruva": ("Fixed", "lasting things: foundations, property, planting, "
               "long-term commitments"),
    "Chara": ("Movable", "movement and change: travel, vehicles, moving, "
              "trying something new"),
    "Ugra": ("Fierce", "bold or hard tasks: competition, confronting "
             "problems, demanding physical work"),
    "Mishra": ("Mixed", "everyday work and routine duties; nothing special "
               "either way"),
    "Kshipra": ("Swift", "quick jobs: trade, learning, medicine, short "
                "trips, finishing tasks"),
    "Mridu": ("Soft", "gentle things: art, music, friendship, romance, "
              "new clothes, celebrations"),
    "Tikshna": ("Sharp", "ending things: cutting ties, clearing clutter, "
                "research, tough decisions"),
}

TARA_MEANING = {
    # tara: (translation, what it means for the day)
    Tara.JANMA: ("birth star", "a mixed day. Look after your health and "
                 "energy."),
    Tara.SAMPAT: ("wealth", "good for money, gains and getting things "
                  "done."),
    Tara.VIPAT: ("danger", "expect obstacles. Avoid risks and new "
                 "ventures."),
    Tara.KSHEMA: ("well-being", "comfort and safety; a steady, protected "
                  "day."),
    Tara.PRATYARI: ("opposition", "people and events may resist you; "
                    "avoid conflict."),
    Tara.SADHAKA: ("achievement", "effort pays off. Push your goals "
                   "forward."),
    Tara.NIDHANA: ("loss", "the weakest star. Rest and avoid starting "
                   "anything important."),
    Tara.MITRA: ("friend", "help from others; good for teamwork and "
                 "meetings."),
    Tara.PARAMA_MITRA: ("best friend", "very supportive; favourable for "
                        "most activities."),
}

CHANDRA_MEANING = {
    ChandraBala.GOOD: "the Moon is well placed from the natal Moon sign",
    ChandraBala.NEUTRAL: "the Moon is neutral from the natal Moon sign",
    ChandraBala.BAD: "the Moon is weak from the natal Moon sign (4th, 8th "
                     "or 12th)",
}


def nakshatra_name(nak: Nakshatra) -> str:
    return nak.name.replace("_", " ").title()


# ── Results ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Window:
    """A named span of local clock time (decimal hours, may exceed 24)."""
    kind: str
    start: float
    end: float

    @property
    def text(self) -> str:
        return f"{format_hours(self.start)}–{format_hours(self.end)}"


@dataclass(frozen=True)
class DayRatingInfo:
    """What the week strip needs: cheap, one Moon position per day."""
    day: Date
    rating: DayRating
    score: int
    nakshatra: Nakshatra
    moon_rasi: Rasi
    tara: Tara
    chandra_bala: ChandraBala
    chandra_house: int


@dataclass(frozen=True)
class DayPlan:
    """Full report for one day."""
    info: DayRatingInfo
    weekday_name: str
    tithi: str
    paksha: str
    yoga: str
    karana: str
    sunrise: float
    sunset: float
    abhijit: Window
    avoid: Tuple[Window, ...] = field(default_factory=tuple)

    @property
    def nakshatra_class(self) -> str:
        return NAKSHATRA_CLASS[self.info.nakshatra]

    @property
    def insight(self) -> str:
        """A short plain-language note on the day's nakshatra."""
        nak = self.info.nakshatra
        label, good_for = CLASS_GUIDANCE[self.nakshatra_class]
        return (f"The Moon is in {nakshatra_name(nak)}, a {label.lower()} "
                f"({self.nakshatra_class}) nakshatra ruled by {nak.lord}. "
                f"It favours {good_for}.")


# ── Helpers ──────────────────────────────────────────────────────────────

def format_hours(h: float) -> str:
    """Decimal local hours → 'HH:MM' (next-day times get a '+1')."""
    total = int(round(h * 60))
    day, minutes = divmod(total, 24 * 60)
    text = f"{minutes // 60:02d}:{minutes % 60:02d}"
    return text + ("+1" if day > 0 else "")


def _score(tara: Tara, chandra: ChandraBala) -> int:
    t = 1 if tara.auspicious else (0 if tara is Tara.JANMA else -1)
    c = {ChandraBala.GOOD: 1, ChandraBala.BAD: -1}.get(chandra, 0)
    return t + c


def _rating(score: int) -> DayRating:
    if score >= 2:
        return DayRating.GREEN
    if score <= -1:
        return DayRating.RED
    return DayRating.AMBER


def _chandra_bala(day_rasi: Rasi, janma_rasi: Rasi) -> Tuple[ChandraBala, int]:
    house = (day_rasi.value - janma_rasi.value) % 12 + 1
    if house in _m._CHANDRA_BALA_GOOD_HOUSES:
        return ChandraBala.GOOD, house
    if house in _m._CHANDRA_BALA_BAD_HOUSES:
        return ChandraBala.BAD, house
    return ChandraBala.NEUTRAL, house


def _midnight(day: Date) -> datetime:
    return datetime(day.year, day.month, day.day)


def _sun_longitude_at_jd(jd: float) -> float:
    from jhora.ephemeris.swe import SE_SUN, SweEngine
    swe = SweEngine()
    swe.set_sidereal_mode("lahiri")
    return swe.calc_planet(SE_SUN, jd).longitude


# ── Public API ───────────────────────────────────────────────────────────

def rate_day(day: Date, natal_moon_lon: float, lat: float, lon: float,
             tz_offset: float) -> DayRatingInfo:
    """Rate ``day`` for a person whose natal Moon is at ``natal_moon_lon``
    (sidereal degrees). ``tz_offset`` is hours east of UTC for that day."""
    janma_nak, _ = Nakshatra.from_longitude(natal_moon_lon)
    janma_rasi = Rasi.from_longitude(natal_moon_lon)
    sunrise, _sunset = _m._sunrise_sunset(_midnight(day), lat, lon, tz_offset)
    moon = _m._moon_longitude_at_jd(sunrise)
    nak, _ = Nakshatra.from_longitude(moon)
    rasi = Rasi.from_longitude(moon)
    tara, _ok = Tara.from_janma(janma_nak, nak)
    chandra, house = _chandra_bala(rasi, janma_rasi)
    score = _score(tara, chandra)
    return DayRatingInfo(day=day, rating=_rating(score), score=score,
                         nakshatra=nak, moon_rasi=rasi, tara=tara,
                         chandra_bala=chandra, chandra_house=house)


def week_of(day: Date) -> List[Date]:
    """The Sunday-to-Saturday week containing ``day``."""
    start = day - timedelta(days=(day.weekday() + 1) % 7)
    return [start + timedelta(days=i) for i in range(7)]


def rate_week(day: Date, natal_moon_lon: float, lat: float, lon: float,
              tz_for_day) -> List[DayRatingInfo]:
    """Ratings for the Sunday–Saturday week around ``day``.

    ``tz_for_day(date) -> east hours`` lets DST-aware zones change
    mid-week.
    """
    return [rate_day(d, natal_moon_lon, lat, lon, tz_for_day(d))
            for d in week_of(day)]


def best_day(week: List[DayRatingInfo]) -> Optional[Date]:
    """The single highest-scoring Green day of the week, if any.

    Ties go to the better Tara (Parama Mitra > Mitra > Sadhaka > Kshema >
    Sampat, the usual strength order), then to the earlier date.
    """
    order = [Tara.SAMPAT, Tara.KSHEMA, Tara.SADHAKA, Tara.MITRA,
             Tara.PARAMA_MITRA]
    greens = [d for d in week if d.rating is DayRating.GREEN]
    if not greens:
        return None
    greens.sort(key=lambda d: (-d.score, -order.index(d.tara), d.day))
    return greens[0].day


def plan_day(day: Date, natal_moon_lon: float, lat: float, lon: float,
             tz_offset: float) -> DayPlan:
    """Full planner entry: rating, panchanga at sunrise and key timings."""
    info = rate_day(day, natal_moon_lon, lat, lon, tz_offset)
    midnight = _midnight(day)
    base_jd = _m._datetime_to_jd(midnight, tz_offset)

    def local(jd: float) -> float:
        return (jd - base_jd) * 24.0

    sunrise_jd, sunset_jd = _m._sunrise_sunset(midnight, lat, lon, tz_offset)
    sun = _sun_longitude_at_jd(sunrise_jd)
    moon = _m._moon_longitude_at_jd(sunrise_jd)
    tithi = _m._tithi(sun, moon)
    if tithi.name == "Poornima/Amavasya":
        tithi_name = "Purnima" if tithi.is_shukla else "Amavasya"
    else:
        tithi_name = tithi.name

    noon = (sunrise_jd + sunset_jd) / 2.0
    abhijit = Window("Abhijit Muhurta", local(noon - 1 / 60.0),
                     local(noon + 1 / 60.0))

    avoid: List[Window] = [
        Window(p.kind, local(p.start), local(p.end))
        for p in _m._inauspicious_periods(midnight, lat, lon, tz_offset)
    ]
    for p in _m._durmuhurta_windows(midnight, lat, lon, tz_offset):
        avoid.append(Window(p.kind, local(p.start), local(p.end)))
    try:
        for p in _m._nakshatra_varjya_windows(midnight, lat, lon, tz_offset):
            avoid.append(Window("Varjyam", local(p.start), local(p.end)))
    except Exception:
        pass
    avoid.sort(key=lambda w: w.start)

    return DayPlan(
        info=info,
        weekday_name=day.strftime("%A"),
        tithi=tithi_name,
        paksha="Shukla" if tithi.is_shukla else "Krishna",
        yoga=_m._YOGA_NAMES[_m._yoga(sun, moon)],
        karana=_m._karana(sun, moon)[1],
        sunrise=local(sunrise_jd),
        sunset=local(sunset_jd),
        abhijit=abhijit,
        avoid=tuple(avoid),
    )


# ── AI narrative facts ───────────────────────────────────────────────────

def dasas_on(cd, day: Date):
    """Vimshottari Mahadasha / Antardasha / Pratyantardasha running on
    ``day`` (``yearly_horoscope.DasaSpan`` items)."""
    from jhora.calc import monthly_horoscope as mh
    return [d for d in mh._dasas(cd, day.year, day.month)
            if d.start <= day < d.end]


def report_facts(plan: DayPlan, cd, week: Optional[List[DayRatingInfo]]
                 = None, place: str = "") -> str:
    """The day's computed facts as plain text, for an AI narrative."""
    from jhora.calc import yearly_horoscope as yh
    info = plan.info
    nak = nakshatra_name(info.nakshatra)
    lagna = cd.lagna.rasi
    moon_from_lagna = (info.moon_rasi.value - lagna.value) % 12 + 1
    tara_word, tara_text = TARA_MEANING[info.tara]
    label, good_for = CLASS_GUIDANCE[plan.nakshatra_class]
    lines = [
        f"DAY: {plan.weekday_name} {info.day:%Y-%m-%d}"
        + (f" (local times for {place})" if place else ""),
        f"Natal Moon sign: {cd.moon.rasi_name}; natal Lagna: "
        f"{lagna.full_name}",
        "",
        f"DAY RATING: {info.rating.value} ({info.rating.summary})",
        f"- Tara Bala: {info.tara.value} ({tara_word}): {tara_text}",
        f"- Chandra Bala: {info.chandra_bala.value}: "
        f"{CHANDRA_MEANING[info.chandra_bala]}; the Moon is in house "
        f"{info.chandra_house} from the natal Moon",
        f"- Moon at sunrise: {nak} in {info.moon_rasi.full_name}, house "
        f"{moon_from_lagna} from the natal Lagna "
        f"({yh.HOUSE_THEMES[moon_from_lagna]})",
        f"- Nakshatra nature: {label} ({plan.nakshatra_class}), favours "
        f"{good_for}",
        "",
        "PANCHANGA AT SUNRISE:",
        f"- Vara {plan.weekday_name}; Tithi {plan.paksha} {plan.tithi}; "
        f"Yoga {plan.yoga}; Karana {plan.karana}",
        f"- Sunrise {format_hours(plan.sunrise)}, sunset "
        f"{format_hours(plan.sunset)}",
        "",
        "TIMINGS (local clock):",
        f"- Best window: {plan.abhijit.kind} {plan.abhijit.text}"
        + (" (traditionally not used on Wednesdays)"
           if plan.weekday_name == "Wednesday" else ""),
    ]
    lines += [f"- Avoid starting things: {w.kind} {w.text}"
              for w in plan.avoid]
    try:
        dasas = dasas_on(cd, info.day)
    except Exception:
        dasas = []
    if dasas:
        lines += ["", "DASA RUNNING (Vimshottari):"]
        for d in dasas:
            where = (f"placed in natal house {d.house}" if d.house
                     else "no house")
            rules = (f", rules houses {', '.join(map(str, d.rules))}"
                     if d.rules else "")
            lines.append(f"- {d.level} {d.lord} ({where}{rules}; themes: "
                         f"{d.themes})")
    if week:
        best = best_day(week)
        lines += ["", "THIS WEEK (day ratings):"]
        lines += [f"- {d.day:%a %Y-%m-%d}: {d.rating.value}"
                  + (" (best day of the week)" if d.day == best else "")
                  for d in week]
    return "\n".join(lines)
