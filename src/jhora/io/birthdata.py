"""Birth data as the command-line app expects it.

Every CLI command takes one argument, ``"YYYY-MM-DD HH:MM:SS TZ LAT LON"``
(see ``jhora.cli.main.parse_birthdata``). The GUI shows the current form in
this form so a chart can be reproduced from a terminal.
"""

from typing import Optional

FORMAT_HINT = "YYYY-MM-DD HH:MM:SS TZ LAT LON"


def format_birthdata(year: int, month: int, day: int, hour: int,
                     minute: int, second: int, tz: str, lat: str,
                     lon: str) -> Optional[str]:
    """The CLI birth-data string, or None when the fields can't make one.

    ``tz``, ``lat`` and ``lon`` are the form's text, kept as typed (no
    rounding) once checked: the parser splits on spaces, so the timezone
    must be one word ("+0530", "-05:00", "America/Chicago"), and latitude
    and longitude must be numbers (north and east positive).
    """
    tz, lat, lon = (tz or "").strip(), (lat or "").strip(), (lon or "").strip()
    if not tz or len(tz.split()) != 1:
        return None
    try:
        lat_v, lon_v = float(lat), float(lon)
    except ValueError:
        return None
    if not (-90 <= lat_v <= 90 and -180 <= lon_v <= 180):
        return None
    return (f"{year:04d}-{month:02d}-{day:02d} "
            f"{hour:02d}:{minute:02d}:{second:02d} {tz} {lat} {lon}")


def example_command(birthdata: str, ayanamsa: str = "lahiri",
                    nodes: str = "mean", command: str = "chart") -> str:
    """A runnable command for the birth data, with only non-default
    calculation options."""
    cmd = f'jyotishraksa {command} "{birthdata}"'
    if ayanamsa and ayanamsa.lower() != "lahiri":
        cmd += f" --ayanamsa {ayanamsa.lower()}"
    if nodes and nodes.lower() != "mean":
        cmd += f" --nodes {nodes.lower()}"
    return cmd
