"""AI narratives saved with a profile (e.g. the yearly horoscope).

One narrative per (profile, kind, period), stored in
``profile_narratives`` and deleted with the profile. The ``year`` column
holds the period: the year (2027) for yearly narratives, year * 100 +
month (202703) for monthly ones (see :func:`month_period`) and YYYYMMDD
for daily ones (see :func:`day_period`). Narratives are written from
the profile's chart, so :func:`jhora.io.profiles.save_profile` drops
them when the birth data changes.
"""

from dataclasses import dataclass
from typing import List, Optional

from jhora.core.database import get_db

YEARLY = "yearly"
MONTHLY = "monthly"
DAILY = "daily"
#: Chart Reading topics; the period is the topic's 1-based position in
#: ``chart_reading.TOPICS``.
CHART_READING = "chart_reading"
#: Yoga summaries with a yearly Prediction (Birth → Yogas); the period is
#: :func:`yoga_period` of the yoga and year.
YOGA = "yoga"
#: Varga summaries with a yearly Prediction (Birth → Varga); the period is
#: :func:`varga_period` of the divisional chart, variant, body and year.
VARGA = "varga"
#: Planet summaries with a yearly Prediction (Birth → Planets); the period
#: is year * 1000 + (Graha value + 1, or 100 for the Lagna).
PLANET = "planet"
#: House summaries with a yearly Prediction (Birth → Houses); the period
#: is year * 100 + house (e.g. 202707).
HOUSE = "house"
#: Dasa readings (Dasas → Reading); the period is :func:`dasa_period` of
#: the running Mahadasha and Antardasha.
DASA = "dasa"
#: Birth → Interpretation topics; the period is the topic's 1-based
#: position in ``interpretation.TOPICS``.
INTERPRETATION = "interpretation"
#: Birth → Nakshatras report on the Janma nakshatra; one per profile
#: (period 1).
NAKSHATRA = "nakshatra"
#: Dashboard → TL;DR (next 30 days); the period is :func:`day_period` of
#: the window's first day.
TLDR = "tldr"
#: AI summaries of Strengths table rows (Shadbala, Ashtakavarga, Arudha...);
#: the period is :func:`row_period` of the table and row.
STRENGTH = "strength"
#: Transits → Transits and Transits → Chakras AI summaries; the period is
#: :func:`day_period` of the day.
TRANSIT = "transit"
CHAKRA = "chakra"


def month_period(year: int, month: int) -> int:
    """Period key for a monthly narrative: 202703 for March 2027."""
    return year * 100 + month


def yoga_period(name: str, category: str, planets, year: int = 0) -> int:
    """Stable period key for one detected yoga: a CRC-32 of its name,
    category and planets (the same yoga in the same chart always maps to
    the same key; different yogas practically never collide), plus the
    year when the summary carries a Prediction."""
    import zlib
    parts = [name, category, ",".join(planets)]
    if year:
        parts.append(str(year))
    text = "|".join(parts)
    return zlib.crc32(text.encode("utf-8"))


def varga_period(level: int, variant: str, body: str, year: int = 0) -> int:
    """Stable period key for one body (a planet or "Lagna") in one
    divisional chart and variant (and, with a Prediction, the year it was
    written): a CRC-32, like :func:`yoga_period`."""
    import zlib
    parts = ["varga", str(level), variant, body]
    if year:
        parts.append(str(year))
    text = "|".join(parts)
    return zlib.crc32(text.encode("utf-8"))


def dasa_period(mahadasha: str, antardasha: str, start: str) -> int:
    """Stable period key for one Mahadasha / Antardasha pair (``start`` is
    the Antardasha's start date, YYYY-MM-DD): a CRC-32."""
    import zlib
    text = "|".join(["dasa", mahadasha.upper(), antardasha.upper(), start])
    return zlib.crc32(text.encode("utf-8"))


def row_period(table: str, cells) -> int:
    """Stable period key for one row of a computed table: a CRC-32."""
    import zlib
    text = "|".join(["row", table, *[str(c) for c in cells]])
    return zlib.crc32(text.encode("utf-8"))


def day_period(year: int, month: int, day: int) -> int:
    """Period key for a daily narrative: 20270315 for 15 March 2027."""
    return year * 10000 + month * 100 + day


@dataclass(frozen=True)
class Narrative:
    profile_id: int
    kind: str
    year: int
    text: str
    model: str = ""
    created_at: str = ""  # UTC, "YYYY-MM-DD HH:MM:SS"


def _from_row(row) -> Narrative:
    return Narrative(row["chart_id"], row["kind"], row["year"], row["text"],
                     row["model"] or "", row["created_at"])


def save_narrative(profile_id: int, kind: str, year: int, text: str,
                   model: str = "") -> None:
    """Insert or replace the narrative for this profile, kind and year."""
    db = get_db()
    db.execute(
        "INSERT INTO profile_narratives (chart_id, kind, year, text, model) "
        "VALUES (?, ?, ?, ?, ?) ON CONFLICT(chart_id, kind, year) DO UPDATE "
        "SET text = excluded.text, model = excluded.model, "
        "created_at = datetime('now')",
        (profile_id, kind, year, text, model or ""))
    db.commit()


def get_narrative(profile_id: int, kind: str,
                  year: int) -> Optional[Narrative]:
    row = get_db().execute(
        "SELECT * FROM profile_narratives WHERE chart_id = ? AND kind = ? "
        "AND year = ?", (profile_id, kind, year)).fetchone()
    return _from_row(row) if row else None


def list_narratives(profile_id: int,
                    kind: Optional[str] = None) -> List[Narrative]:
    sql = "SELECT * FROM profile_narratives WHERE chart_id = ?"
    args: tuple = (profile_id,)
    if kind:
        sql += " AND kind = ?"
        args += (kind,)
    return [_from_row(r) for r in
            get_db().execute(sql + " ORDER BY kind, year", args)]


def delete_narratives(profile_id: int, kind: Optional[str] = None,
                      year: Optional[int] = None) -> None:
    sql = "DELETE FROM profile_narratives WHERE chart_id = ?"
    args: tuple = (profile_id,)
    if kind:
        sql += " AND kind = ?"
        args += (kind,)
    if year is not None:
        sql += " AND year = ?"
        args += (year,)
    db = get_db()
    db.execute(sql, args)
    db.commit()
