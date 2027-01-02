"""Birth Data page → command-line birth data string (and back)."""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.cli.main import parse_birthdata
from jhora.io.birthdata import example_command, format_birthdata


@pytest.mark.parametrize("tz, lat, lon", [
    ("+0530", "13.0827", "80.2707"),
    ("-0500", "40.7128", "-74.0060"),
    ("America/Chicago", "41.8781", "-87.6298"),
    ("-05:00", "-33.87", "151.21"),
])
def test_round_trips_through_cli_parser(tz, lat, lon):
    text = format_birthdata(1970, 4, 4, 17, 48, 20, tz, lat, lon)
    bd = parse_birthdata(text)
    assert (bd["year"], bd["month"], bd["day"]) == (1970, 4, 4)
    assert bd["hour"] == pytest.approx(17 + 48 / 60 + 20 / 3600)
    assert bd["tz"] == tz
    assert bd["lat"] == float(lat) and bd["lon"] == float(lon)


def test_keeps_typed_text_and_pads():
    assert format_birthdata(999, 1, 2, 3, 4, 5, " +0100 ", "45.41",
                            "11.88") == "0999-01-02 03:04:05 +0100 45.41 11.88"


@pytest.mark.parametrize("tz, lat, lon", [
    ("", "1", "2"), ("UTC +5", "1", "2"), ("+0530", "", "2"),
    ("+0530", "north", "2"), ("+0530", "91", "2"), ("+0530", "1", "181"),
])
def test_invalid_fields_give_none(tz, lat, lon):
    assert format_birthdata(2000, 1, 1, 0, 0, 0, tz, lat, lon) is None


def test_example_command_adds_only_non_defaults():
    bd = "2000-01-01 00:00:00 +0000 51.5 -0.12"
    assert example_command(bd) == f'jyotishraksa chart "{bd}"'
    assert example_command(bd, "Raman", "true") == \
        f'jyotishraksa chart "{bd}" --ayanamsa raman --nodes true'


def test_example_command_runs(monkeypatch):
    """The command the GUI suggests is accepted by the real CLI."""
    import shlex
    from typer.testing import CliRunner
    import jhora.cli.main as cli
    bd = "1970-04-04 17:48:20 +0530 13.0827 80.2707"
    args = shlex.split(example_command(bd, "raman", "true"))[1:]
    result = CliRunner().invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert "Rasi Chart" in result.output


@pytest.fixture
def window():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    from jhora.ui.main_window import MainWindow
    w = MainWindow()
    yield w
    w.close()
    w.deleteLater()
    app.processEvents()


def test_gui_box_tracks_the_form(window):
    from PyQt6.QtCore import QDate, QTime
    from PyQt6.QtWidgets import QApplication
    window.date_input.setDate(QDate(1990, 1, 15))
    window.time_input.setTime(QTime(8, 30, 5))
    window.tz_input.setText("-0500")
    window.lat_input.setText("40.7128")
    window.lon_input.setText("-74.0060")
    assert window.cli_birthdata.text() == \
        "1990-01-15 08:30:05 -0500 40.7128 -74.0060"
    assert window.cli_example.text() == \
        'jyotishraksa chart "1990-01-15 08:30:05 -0500 40.7128 -74.0060"'
    window.nodes_combo.setCurrentText("true")
    assert window.cli_example.text().endswith("--nodes true")

    window.cli_copy_btn.click()
    assert QApplication.clipboard().text() == window.cli_birthdata.text()
    window.cli_copy_cmd_btn.click()
    assert QApplication.clipboard().text() == window.cli_example.text()

    window.lat_input.setText("")
    assert window.cli_birthdata.text() == ""
    assert "Fill in" in window.cli_birthdata.placeholderText()
    assert not window.cli_copy_btn.isEnabled()
    assert window.cli_example.text() == ""


def test_gui_box_follows_loaded_profile(window):
    from jhora.io import profiles as ps
    p = ps.Profile(name="Chicago", year=1985, month=6, day=1, hour=9,
                   minute=15, second=0, tz="America/Chicago",
                   latitude=41.8781, longitude=-87.6298)
    window._fill_form_from_profile(p)
    assert window.cli_birthdata.text() == \
        "1985-06-01 09:15:00 America/Chicago 41.8781 -87.6298"
