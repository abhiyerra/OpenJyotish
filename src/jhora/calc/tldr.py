"""Dashboard → TL;DR: the next 30 days in brief, with an AI list of three
things to focus on and three to avoid.

:func:`report_facts` gathers only computed timing for the window: the
running Vimshottari periods (and any change inside it), each planet's
transit sign, house from the Moon and the Lagna and whether that house is
favourable (gochara), sign changes and retrograde stations in the window,
Saturn's Sade Sati status, and the best and hardest days by Tara and
Chandra Bala.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional

from jhora.calc import yearly_horoscope as yh
from jhora.charts.chart import ChartBuilder, ChartData
from jhora.types.graha import Graha
from jhora.types.rasi import Rasi

WINDOW_DAYS = 30
PLANETS = (Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY, Graha.JUPITER,
           Graha.VENUS, Graha.SATURN, Graha.RAHU, Graha.KETU)
# The Moon changes sign every ~2.5 days: summarised by the day ratings.
_TRANSITING = tuple(g for g in PLANETS if g is not Graha.MOON)


def _east_offset(cd: ChartData, d: date) -> float:
    from datetime import datetime
    return -ChartBuilder._parse_tz(cd.timezone,
                                   datetime(d.year, d.month, d.day, 12))


def _dasa_lines(cd: ChartData, start: date, end: date) -> List[str]:
    from jhora.calc import dasa_reading as dr
    cur = dr.current_dasas(cd, start)
    if cur is None:
        return []
    lines = ["RUNNING DASAS:"]
    periods = [cur.mahadasha, cur.antardasha]
    if cur.pratyantardasha is not None:
        periods.append(cur.pratyantardasha)
    for s in periods:
        change = " (ends inside the window)" if s.end <= end else ""
        lines.append(f"- {s.level} of {s.lord.title()}: {s.start:%Y-%m-%d} "
                     f"to {s.end:%Y-%m-%d}{change}; lord in natal house "
                     f"{s.house}, rules houses "
                     f"{', '.join(map(str, s.rules)) or 'none'}")
    nxt = dr.current_dasas(cd, min(end, cur.antardasha.end))
    if cur.antardasha.end <= end and nxt is not None:
        lines.append(f"- New Antardasha of {nxt.antardasha.lord.title()} "
                     f"from {nxt.antardasha.start:%Y-%m-%d}")
    return lines


def _transit_lines(cd: ChartData, start: date, end: date) -> List[str]:
    pos = yh._position_fn(cd)
    moon = cd.moon.rasi.value
    lagna = cd.lagna.rasi.value
    lines = ["TRANSITS (house from the natal Moon / from the Lagna; "
             "gochara verdict from the Moon):"]
    events = []
    for g in _TRANSITING:
        days = []
        d = start
        while d <= end:
            lon, retro = pos(g, yh._jd(d))
            days.append((d, int(lon // 30) % 12, retro))
            d += timedelta(days=1)
        s0 = days[0][1]
        hm = yh._house(s0, moon)
        good = hm in yh.TRANSIT_GOOD.get(g, ())
        lines.append(f"- {g.name.title()} in {Rasi(s0).full_name}"
                     f"{' (retrograde)' if days[0][2] and not g.is_node else ''}"
                     f": house {hm} from Moon / {yh._house(s0, lagna)} from "
                     f"Lagna - {'favourable' if good else 'unfavourable'}")
        for (_, ps, pr), (cdate, cs, cr) in zip(days, days[1:]):
            if cs != ps:
                hm2 = yh._house(cs, moon)
                ok = hm2 in yh.TRANSIT_GOOD.get(g, ())
                events.append((cdate, f"{g.name.title()} enters "
                               f"{Rasi(cs).full_name} (house {hm2} from "
                               f"Moon, {'favourable' if ok else 'unfavourable'})"))
            if cr != pr and not g.is_node:
                events.append((cdate, f"{g.name.title()} turns "
                               f"{'retrograde' if cr else 'direct'}"))
    if events:
        lines.append("CHANGES IN THE WINDOW:")
        lines += [f"- {d:%Y-%m-%d}: {text}" for d, text in sorted(events)]
    sat = int(pos(Graha.SATURN, yh._jd(start))[0] // 30) % 12
    try:
        from jhora.calc.gochara import sade_sati_status
        status = sade_sati_status(moon, sat)
        lines.append(f"Sade Sati: running, Saturn {status}" if status
                     else "Sade Sati: not running")
    except Exception:
        pass
    return lines


def _day_lines(cd: ChartData, start: date, end: date) -> List[str]:
    from jhora.calc.daily_planner import rate_day
    rated = []
    d = start
    while d <= end:
        try:
            rated.append(rate_day(d, cd.moon.longitude, cd.latitude,
                                  cd.longitude, _east_offset(cd, d)))
        except Exception:
            pass
        d += timedelta(days=1)
    if not rated:
        return []
    best = sorted(rated, key=lambda r: (-r.score, r.day))[:5]
    hard = sorted(rated, key=lambda r: (r.score, r.day))[:5]
    counts = {}
    for r in rated:
        counts[r.rating.name.lower()] = counts.get(r.rating.name.lower(), 0) + 1

    def fmt(r):
        return (f"{r.day:%a %d %b} "
                f"({r.tara.name.replace('_', ' ').title()} Tara)")
    return ["DAY RATINGS (Tara and Chandra Bala): " + ", ".join(
                f"{n} {k}" for k, n in sorted(counts.items())),
            "Best days: " + "; ".join(fmt(r) for r in sorted(
                best, key=lambda r: r.day)),
            "Hardest days: " + "; ".join(fmt(r) for r in sorted(
                hard, key=lambda r: r.day))]


def report_facts(cd: ChartData, start: Optional[date] = None) -> str:
    """The next 30 days' computed timing, as plain text for the AI."""
    start = start or date.today()
    end = start + timedelta(days=WINDOW_DAYS)
    lines = [f"WINDOW: {start:%Y-%m-%d} to {end:%Y-%m-%d} (30 days)",
             f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
             f"{cd.moon.rasi_name}", ""]
    lines += _dasa_lines(cd, start, end) + [""]
    lines += _transit_lines(cd, start, end) + [""]
    lines += _day_lines(cd, start, end)
    return "\n".join(lines).strip()
