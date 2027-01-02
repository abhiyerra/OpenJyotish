"""Facts for the AI summaries on Transits → Transits and Transits →
Chakras, built from the same engine results those tabs show."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from jhora.charts.chart import ChartData
from jhora.types.rasi import Rasi


def transit_facts(cd: ChartData, today: Optional[date] = None) -> str:
    """Today's transits against the natal chart (houses from the Lagna and
    Moon, Ashtakavarga bindus, gochara verdict), the changes in the next
    30 days, and the Sade Sati timeline."""
    from jhora.calc import tldr
    from jhora.calc.gochara import compute_transits, sade_sati_timeline
    today = today or date.today()
    res = compute_transits(cd)
    lines = [f"DATE: {today:%Y-%m-%d}",
             f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
             f"{cd.moon.rasi_name}", "",
             "TRANSITS NOW (house from Lagna / from Moon; BAV = the "
             "planet's own bindus in that sign, SAV = all bindus; gochara "
             "verdict from the Moon):"]
    for e in res.entries:
        lines.append(
            f"- {e.graha.name.title()} in {Rasi(e.transit_rasi).full_name} "
            f"{e.transit_degrees:.1f}°{' retrograde' if e.is_retrograde else ''}"
            f": house {e.house_from_lagna} / {e.house_from_moon}; BAV "
            f"{e.bav_score}, SAV {e.sav_score}; "
            f"{'favourable' if e.is_favorable else 'unfavourable'}")
    changes = [l for l in tldr._transit_lines(
        cd, today, today + timedelta(days=30)) if l.startswith("- 20")]
    if changes:
        lines += ["", "CHANGES IN THE NEXT 30 DAYS:"] + changes
    try:
        phases = sade_sati_timeline(cd.moon.rasi.value,
                                    getattr(cd, "ayanamsa_name", "lahiri"))
        now = [p for p in phases if p.start <= today <= p.end]
        nxt = [p for p in phases if p.start > today][:2]
        lines.append("")
        for p in now:
            lines.append(f"Saturn phase now: {p.kind} ({p.phase}), Saturn in "
                         f"{Rasi(p.sign).full_name}, {p.start} to {p.end}")
        for p in nxt:
            lines.append(f"Next Saturn phase: {p.kind} ({p.phase}) from "
                         f"{p.start}")
        if not now:
            lines.append("Saturn phase now: none (no Sade Sati, Kantaka or "
                         "Ashtama Shani)")
    except Exception:
        pass
    return "\n".join(lines)


def chakra_facts(cd: ChartData, ref: Optional[int] = None) -> str:
    """Sarvatobhadra vedha of the reference (Janma) nakshatra, the current
    transits in the vedha nakshatras, and the Kota Chakra."""
    from jhora.calc.chakras import (kota_chakra, nakshatra_names,
                                    sarvatobhadra_vedha)
    from jhora.calc.gochara import compute_transits
    from jhora.types.nakshatra import Nakshatra
    names = nakshatra_names()
    if ref is None:
        ref = int(cd.moon.nakshatra)
    vedha = sarvatobhadra_vedha(ref)
    in_nak = {}
    try:
        for e in compute_transits(cd).entries:
            lon = (e.transit_rasi * 30 + e.transit_degrees) % 360
            nak, _ = Nakshatra.from_longitude(lon)
            in_nak.setdefault(int(nak), []).append(e.graha.name.title())
    except Exception:
        pass
    lines = [f"REFERENCE (Janma) NAKSHATRA: {names[ref]}",
             f"Transiting planets in it now: "
             f"{', '.join(in_nak.get(ref, [])) or 'none'}",
             "",
             "SARVATOBHADRA VEDHA (nakshatras that obstruct the reference; "
             "a planet transiting one of them strikes it - benefics "
             "protect, malefics trouble):"]
    for v in vedha:
        who = in_nak.get(v["nakshatra"], [])
        lines.append(f"- {names[v['nakshatra']]} ({v['direction']}): "
                     f"transiting now: {', '.join(who) or 'none'}")
    lines += ["", "KOTA CHAKRA:", kota_chakra(ref)]
    return "\n".join(lines)
