"""Birth profiles — named people with their birth data.

A profile is a row in the existing ``charts`` table (so charts saved
earlier via File → Save to Database appear as profiles too), plus the
form fields needed to restore it exactly: sex, the timezone text as typed,
the lunar-node mode, and the profile type (a person, a partnership, a
home, an organization, a product or a nation).

Storage conventions match ``save_chart_to_db`` / JHD: ``tz_offset`` is
east-positive hours (India = +5.5) and ``longitude`` is stored west-positive
(the negated east-positive form value). ``Profile`` itself always uses the
form's conventions: east-positive longitude and the timezone string.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, NamedTuple, Optional

from jhora.charts.chart import ChartBuilder
from jhora.core.database import get_db


class ProfileType(NamedTuple):
    key: str  # stored in charts.profile_type
    label: str  # singular, for the Type selector
    plural: str  # sidebar group header
    name_hint: str  # Name field placeholder
    moment: str  # the moment the chart is cast for
    description: str  # what the type covers (Type selector tooltip)


PERSON = "person"
INDIVIDUAL = PERSON  # the chart of one person (sex applies)
PARTNERSHIP = "partnership"  # business partnerships and marriages

PROFILE_TYPES = (
    ProfileType(PERSON, "Person", "People", "Person's name",
                "Physical birth", "One person's birth chart"),
    ProfileType(PARTNERSHIP, "Partnership", "Partnerships",
                "Partners' names", "Solemnization or signing",
                "Business partnerships and marriages: cast for the "
                "signing of the partnership or the solemnization of the "
                "marriage"),
    ProfileType("home", "Home", "Homes", "Home name or address",
                "Griha Pravesha", "A home, cast for moving in"),
    ProfileType("organization", "Organization", "Organizations",
                "Organization name", "Incorporation",
                "A company, charity or other body, cast for its "
                "incorporation"),
    ProfileType("product", "Product", "Products", "Product name",
                "Initial launch", "A product or service, cast for its "
                "first launch"),
    ProfileType("nation", "Nation", "Nations", "Nation name",
                "Founding or independence",
                "A country, cast for its founding or independence"),
)
_TYPES_BY_KEY = {t.key: t for t in PROFILE_TYPES}
#: Keys written by earlier builds.
_LEGACY_KEYS = {"individual": PERSON, "country": "nation",
               "marriage": PARTNERSHIP}


def profile_type(key: Optional[str]) -> ProfileType:
    """The type for a stored key. Blank or unknown means Person: charts
    saved before profile types existed were people."""
    k = (key or "").strip().lower()
    k = _LEGACY_KEYS.get(k, k)
    return _TYPES_BY_KEY.get(k, _TYPES_BY_KEY[PERSON])


@dataclass
class Profile:
    name: str
    year: int
    month: int
    day: int
    hour: int = 0
    minute: int = 0
    second: int = 0
    tz: str = ""  # as typed: "+0530", "-05:00", "Asia/Kolkata", ...
    latitude: float = 0.0
    longitude: float = 0.0  # east-positive, as in the form
    city: str = ""
    sex: str = ""  # "Male" | "Female" | ""
    ayanamsa: str = "lahiri"
    nodes: str = "mean"
    type: str = INDIVIDUAL  # a PROFILE_TYPES key
    id: Optional[int] = None

    @property
    def is_individual(self) -> bool:
        return self.type == INDIVIDUAL

    @property
    def time_hours(self) -> float:
        return self.hour + self.minute / 60.0 + self.second / 3600.0


#: Columns that change the chart itself (vs. name, city, sex, type).
_CHART_FIELDS = ("day", "month", "year", "time_hours", "tz_offset",
                 "latitude", "longitude", "ayanamsa", "nodes")


_DEFAULTS = {"nodes": "mean", "ayanamsa": "lahiri"}


def _chart_changed(old_row, values: dict) -> bool:
    keys = old_row.keys()
    for k in _CHART_FIELDS:
        old = old_row[k] if k in keys else None
        new = values[k]
        if isinstance(new, float) and old is not None:
            if abs(float(old) - new) > 1e-6:  # form text round-trips
                return True
        elif (old or _DEFAULTS.get(k, "")) != (new or _DEFAULTS.get(k, "")):
            return True
    return False


def _east_offset(tz: str, p: Profile) -> float:
    # _parse_tz is west-positive; the date resolves historical DST.
    ref = datetime(p.year, p.month, p.day, p.hour, p.minute)
    return -ChartBuilder._parse_tz(tz, ref)


def _from_row(row) -> Profile:
    keys = row.keys()
    total = int(round(float(row["time_hours"]) * 3600))
    total = min(max(total, 0), 24 * 3600 - 1)
    # Legacy rows have no tz text: rebuild it unambiguously ('-0500'), as
    # signed decimals like '-5.0' would parse as UTC+5.
    tz = (row["tz"] if "tz" in keys else "") or \
        ChartBuilder.format_tz(float(row["tz_offset"]))
    return Profile(
        id=row["id"],
        name=row["name"],
        year=row["year"], month=row["month"], day=row["day"],
        hour=total // 3600, minute=(total % 3600) // 60, second=total % 60,
        tz=tz,
        latitude=float(row["latitude"]),
        longitude=-float(row["longitude"]),
        city=row["city"] or "",
        sex=(row["sex"] if "sex" in keys else "") or "",
        ayanamsa=row["ayanamsa"] or "lahiri",
        nodes=(row["nodes"] if "nodes" in keys else "") or "mean",
        type=profile_type(row["profile_type"] if "profile_type" in keys
                          else "").key,
    )


def list_profiles() -> List[Profile]:
    """All profiles, alphabetical by name (case-insensitive)."""
    rows = get_db().execute(
        "SELECT * FROM charts ORDER BY name COLLATE NOCASE, id").fetchall()
    return [_from_row(r) for r in rows]


def get_profile(profile_id: int) -> Optional[Profile]:
    row = get_db().execute("SELECT * FROM charts WHERE id = ?",
                           (profile_id,)).fetchone()
    return _from_row(row) if row else None


def find_profile(name: str) -> Optional[Profile]:
    """The profile with this name (case-insensitive; newest if duplicated)."""
    name = (name or "").strip()
    if not name:
        return None
    row = get_db().execute(
        "SELECT * FROM charts WHERE name = ? COLLATE NOCASE "
        "ORDER BY id DESC LIMIT 1", (name,)).fetchone()
    return _from_row(row) if row else None


def save_profile(p: Profile) -> int:
    """Insert (``p.id`` None) or update the profile; returns its id."""
    name = (p.name or "").strip()
    if not name:
        raise ValueError("A profile needs a name.")
    values = dict(
        name=name, day=p.day, month=p.month, year=p.year,
        time_hours=p.time_hours, tz_offset=_east_offset(p.tz, p),
        latitude=p.latitude, longitude=-p.longitude,
        ayanamsa=p.ayanamsa or "lahiri", city=p.city or "",
        sex=(p.sex or "") if p.is_individual else "",
        tz=p.tz or "", nodes=p.nodes or "mean",
        profile_type=profile_type(p.type).key,
    )
    db = get_db()
    if p.id is None:
        cols = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        cur = db.execute(f"INSERT INTO charts ({cols}) VALUES ({marks})",
                         tuple(values.values()))
        profile_id = int(cur.lastrowid or 0)
    else:
        profile_id = int(p.id)
        old = db.execute("SELECT * FROM charts WHERE id = ?",
                         (profile_id,)).fetchone()
        sets = ", ".join(f"{k} = ?" for k in values)
        cur = db.execute(f"UPDATE charts SET {sets} WHERE id = ?",
                         (*values.values(), profile_id))
        if cur.rowcount == 0:
            raise KeyError(f"Profile {profile_id} no longer exists.")
        # Stored planet positions belong to the old birth data.
        db.execute("DELETE FROM chart_planets WHERE chart_id = ?",
                   (profile_id,))
        # So do AI narratives, but keep them when only the name, city,
        # sex or type changed.
        if old is not None and _chart_changed(old, values):
            db.execute("DELETE FROM profile_narratives WHERE chart_id = ?",
                       (profile_id,))
    db.commit()
    p.id, p.name = profile_id, name
    return profile_id


def delete_profile(profile_id: int) -> None:
    db = get_db()
    db.execute("DELETE FROM profile_narratives WHERE chart_id = ?",
               (profile_id,))
    db.execute("DELETE FROM chart_planets WHERE chart_id = ?", (profile_id,))
    db.execute("DELETE FROM charts WHERE id = ?", (profile_id,))
    db.commit()
