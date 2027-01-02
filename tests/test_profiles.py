"""Birth profiles: storage (jhora.io.profiles) and the GUI controls.

Profiles are rows of the existing charts table; every test runs on the
throwaway per-test database from conftest.
"""

import os
import sqlite3
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jhora.charts.chart import ChartBuilder
from jhora.io import profiles as ps
from jhora.io.profiles import Profile


def _ravi(**kw):
    base = dict(name="Ravi", year=1970, month=4, day=4, hour=17, minute=48,
                second=20, tz="+0530", latitude=13.0827, longitude=80.2707,
                city="Chennai", sex="Male", ayanamsa="lahiri", nodes="mean")
    base.update(kw)
    return Profile(**base)


# ── Storage ────────────────────────────────────────────────────────────

class TestStorage:
    def test_round_trip_keeps_every_form_field(self):
        pid = ps.save_profile(_ravi(sex="Female", nodes="true",
                                    ayanamsa="raman"))
        got = ps.get_profile(pid)
        assert got == _ravi(id=pid, sex="Female", nodes="true",
                            ayanamsa="raman")

    def test_storage_uses_chart_table_conventions(self):
        """tz_offset east-positive, longitude west-positive (JHD style)."""
        from jhora.core.database import get_db
        pid = ps.save_profile(_ravi(name="Portland", tz="-0700",
                                    latitude=45.52, longitude=-122.68))
        row = get_db().execute("SELECT * FROM charts WHERE id = ?",
                               (pid,)).fetchone()
        assert row["tz_offset"] == pytest.approx(-7.0)
        assert row["longitude"] == pytest.approx(122.68)
        assert ps.get_profile(pid).longitude == pytest.approx(-122.68)

    def test_iana_tz_kept_verbatim_and_dst_resolved(self):
        from jhora.core.database import get_db
        pid = ps.save_profile(_ravi(name="NY", tz="America/New_York",
                                    month=7, latitude=40.71,
                                    longitude=-74.0))
        assert ps.get_profile(pid).tz == "America/New_York"
        off = get_db().execute("SELECT tz_offset FROM charts WHERE id = ?",
                               (pid,)).fetchone()[0]
        assert off == pytest.approx(-4.0)  # EDT on the birth date

    def test_update_in_place(self):
        p = _ravi()
        pid = ps.save_profile(p)
        p.hour, p.city = 6, "Madras"
        assert ps.save_profile(p) == pid
        assert ps.get_profile(pid).hour == 6
        assert len(ps.list_profiles()) == 1

    def test_update_of_deleted_profile_raises(self):
        p = _ravi()
        ps.save_profile(p)
        ps.delete_profile(p.id)
        with pytest.raises(KeyError):
            ps.save_profile(p)

    def test_name_required(self):
        with pytest.raises(ValueError):
            ps.save_profile(_ravi(name="  "))

    def test_find_is_case_insensitive(self):
        pid = ps.save_profile(_ravi())
        assert ps.find_profile("  ravi ").id == pid
        assert ps.find_profile("Someone") is None
        assert ps.find_profile("") is None

    def test_list_sorted_by_name(self):
        for n in ("zoe", "Amit", "meera"):
            ps.save_profile(_ravi(name=n))
        assert [p.name for p in ps.list_profiles()] == ["Amit", "meera",
                                                        "zoe"]

    def test_delete(self):
        from jhora.core.database import get_db
        pid = ps.save_profile(_ravi())
        get_db().execute("INSERT INTO chart_planets (chart_id, graha, "
                         "longitude) VALUES (?, 0, 1.0)", (pid,))
        ps.delete_profile(pid)
        assert ps.get_profile(pid) is None
        assert get_db().execute("SELECT COUNT(*) FROM chart_planets"
                                ).fetchone()[0] == 0


class TestLegacyCharts:
    """Charts saved before profiles (File → Save to Database)."""

    def _legacy(self, tz_offset, longitude):
        from jhora.io.jhd_parser import save_chart_to_db
        return save_chart_to_db(
            name="Old chart", day=1, month=1, year=1990,
            time_hours=10.5 + 7 / 3600, tz_offset=tz_offset,
            latitude=40.0, longitude=longitude, city="Somewhere")

    @pytest.mark.parametrize("east, text", [(5.5, "+0530"), (-5.0, "-0500"),
                                            (0.0, "+0000"),
                                            (5.75, "+0545"),
                                            (-3.5, "-0330")])
    def test_tz_rebuilt_unambiguously(self, east, text):
        from jhora.core.database import get_db
        pid = self._legacy(tz_offset=east, longitude=74.0)
        get_db().execute("UPDATE charts SET tz = '' WHERE id = ?", (pid,))
        tz = ps.get_profile(pid).tz
        assert tz == text
        # What the form shows must parse back to the same UTC offset.
        assert -ChartBuilder._parse_tz(tz) == pytest.approx(east)

    def test_lmt_offset_keeps_fractional_minutes(self):
        pid = self._legacy(tz_offset=4.654444, longitude=-69.82)
        tz = ps.get_profile(pid).tz
        assert tz == "+04:39.27"
        assert -ChartBuilder._parse_tz(tz) == pytest.approx(4.654444,
                                                            abs=1e-3)

    def test_legacy_row_loads_as_profile(self):
        pid = self._legacy(tz_offset=-5.0, longitude=74.0)
        p = ps.get_profile(pid)
        assert p.tz == "-0500"
        assert p.longitude == pytest.approx(-74.0)
        assert (p.hour, p.minute, p.second) == (10, 30, 7)
        assert p.sex == "" and p.nodes == "mean"


def test_columns_added_to_existing_charts_table(tmp_path):
    """An older DB (charts without profile columns) gains them on open."""
    from jhora.core import database as db
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE schema_version (version INTEGER);
        INSERT INTO schema_version VALUES (2);
        CREATE TABLE charts (id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            day INTEGER NOT NULL, month INTEGER NOT NULL,
            year INTEGER NOT NULL, time_hours REAL NOT NULL,
            tz_offset REAL NOT NULL, latitude REAL NOT NULL,
            longitude REAL NOT NULL, ayanamsa TEXT DEFAULT 'lahiri',
            city TEXT DEFAULT '', country TEXT DEFAULT '');
        INSERT INTO charts (name, day, month, year, time_hours, tz_offset,
                            latitude, longitude)
        VALUES ('Kept', 1, 2, 1980, 12.0, 1.0, 45.0, -11.0);
    """)
    con.commit()
    con.close()
    db.set_db_path(path)
    cols = {r[1] for r in db.get_db().execute("PRAGMA table_info(charts)")}
    assert {"sex", "tz", "nodes", "profile_type"} <= cols
    assert [p.name for p in ps.list_profiles()] == ["Kept"]


# ── GUI ─────────────────────────────────────────────────────────────────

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


@pytest.fixture
def auto_yes(monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    asked = []

    def _yes(*a, **k):
        asked.append(a[2] if len(a) > 2 else "")
        return QMessageBox.StandardButton.Yes
    monkeypatch.setattr(QMessageBox, "question", _yes)
    return asked


def _fill(w, name="Ravi"):
    from PyQt6.QtCore import QDate, QTime
    w.name_input.setText(name)
    w.date_input.setDate(QDate(1970, 4, 4))
    w.time_input.setTime(QTime(17, 48, 20))
    w.tz_input.setText("+0530")
    w.lat_input.setText("13.0827")
    w.lon_input.setText("80.2707")
    w.city_input.blockSignals(True)
    w.city_input.setText("Chennai")
    w.city_input.blockSignals(False)
    w.sex_female.setChecked(True)


def _names(w):
    return [w.profile_list.item(i).text()
            for i in range(w.profile_list.count())]


class TestGui:
    def test_starts_empty(self, window):
        assert window.profile_list.count() == 0
        assert not window.profile_empty.isHidden()
        assert window.profile_delete_btn.isHidden()

    def test_save_adds_to_sidebar_and_shows_delete(self, window):
        _fill(window)
        window.profile_save_btn.click()
        assert _names(window) == ["Ravi"]
        assert window.profile_empty.isHidden()
        assert not window.profile_delete_btn.isHidden()
        assert window.profile_list.currentItem().text() == "Ravi"

    def test_delete_button_tracks_name(self, window):
        _fill(window)
        window.profile_save_btn.click()
        window.name_input.setText("Someone new")
        assert window.profile_delete_btn.isHidden()
        window.name_input.setText("ravi")
        assert not window.profile_delete_btn.isHidden()

    def test_resave_same_name_updates(self, window, auto_yes):
        from PyQt6.QtCore import QTime
        _fill(window)
        window.profile_save_btn.click()
        window.time_input.setTime(QTime(6, 0, 0))
        window.profile_save_btn.click()
        assert _names(window) == ["Ravi"]
        assert auto_yes == []  # updating the loaded profile: no prompt
        assert ps.find_profile("Ravi").hour == 6

    def test_new_name_creates_second_profile(self, window):
        _fill(window)
        window.profile_save_btn.click()
        window.name_input.setText("Asha")
        window.profile_save_btn.click()
        assert _names(window) == ["Asha", "Ravi"]

    def test_overwriting_other_profile_asks(self, window, auto_yes):
        _fill(window, "Ravi")
        window.profile_save_btn.click()
        _fill(window, "Asha")
        window.profile_save_btn.click()
        window.name_input.setText("Ravi")  # current profile is Asha
        window.profile_save_btn.click()
        assert len(auto_yes) == 1
        assert _names(window) == ["Asha", "Ravi"]

    def test_click_loads_and_calculates(self, window):
        _fill(window, "Ravi")
        window.profile_save_btn.click()
        window._set_example_data()
        window.name_input.clear()
        window.chart_data = None
        window._on_profile_selected(window.profile_list.item(0))
        assert window.name_input.text() == "Ravi"
        assert window.time_input.time().second() == 20
        assert window.tz_input.text() == "+0530"
        assert window.lon_input.text() == "80.2707"
        assert window.sex_female.isChecked()
        assert window.city_input.text() == "Chennai"
        assert window.city_results.isHidden()
        assert window.chart_data is not None
        assert "Ravi" in window.windowTitle()
        assert window.profile_list.currentItem().text() == "Ravi"

    def test_loading_profile_keeps_current_page(self, window):
        _fill(window, "Ravi")
        window.profile_save_btn.click()
        window.nav_list.setCurrentRow(2)  # Dasas
        window._on_profile_selected(window.profile_list.item(0))
        assert window.nav_list.currentRow() == 2
        assert window.chart_data is not None

    def test_calculate_button_still_lands_on_chart(self, window):
        _fill(window)
        window.nav_list.setCurrentRow(1)  # Birth
        window.calc_btn.click()
        assert window.nav_list.currentRow() == 1
        assert window.birth_tabs.tabText(
            window.birth_tabs.currentIndex()) == "Chart"

    def test_muhurta_follows_the_loaded_profile(self, window):
        from PyQt6.QtCore import QDate, QTime
        _fill(window, "Ravi")
        window.profile_save_btn.click()
        ravi = window._current_profile_id
        window._start_new_profile()
        window.name_input.setText("Sita")
        window.date_input.setDate(QDate(1985, 11, 2))
        window.time_input.setTime(QTime(6, 15, 0))
        window.tz_input.setText("+0100")
        window.lat_input.setText("45.4100")
        window.lon_input.setText("11.8800")
        window.profile_save_btn.click()
        window._on_calculate(land_on_chart=False)
        # Today's date (not the birth date), at the profile's place.
        assert window.muhurta_date.date() == QDate.currentDate()
        assert window.muhurta_tz.text() == "+0100"
        assert window.muhurta_lat.text() == "45.4100"
        window.muhurta_date.setDate(QDate(2030, 1, 1))
        window._load_profile(ravi)
        assert window.muhurta_date.date() == QDate.currentDate()
        assert window.muhurta_tz.text() == "+0530"
        assert window.muhurta_city.text() == "Chennai"
        assert window.muhurta_lat.text() == "13.0827"
        assert window.muhurta_lon.text() == "80.2707"

    def test_muhurta_find_city(self, window):
        from jhora.io.atlas import AtlasCity, StaticAtlasReader
        window._atlas = StaticAtlasReader([
            AtlasCity("Berlin", 52.52, 13.405, 1.0, "DE",
                      country_name="Germany")])
        window.muhurta_city.setText("Berl")
        window.muhurta_city_btn.click()
        results = window.muhurta_city_results
        assert not results.isHidden() and results.count() >= 1
        item = results.item(0)
        window._on_muhurta_city_selected(item)
        city = item.data(0x0100)  # Qt.UserRole
        assert window.muhurta_lat.text() == f"{city.latitude:.4f}"
        assert window.muhurta_lon.text() == f"{city.longitude:.4f}"
        assert window.muhurta_tz.text() == "+0100"
        assert window.muhurta_city.text() == "Berlin"
        assert results.isHidden()
        window.muhurta_city.setText("C")
        window.muhurta_city_btn.click()
        assert results.isHidden()

    def test_remedies_partner_is_a_profile(self, window, monkeypatch):
        import jhora.calc.remedies as rem
        _fill(window, "Ravi")
        window.profile_save_btn.click()
        window._start_new_profile()
        window.name_input.setText("Sita")
        window.sex_female.setChecked(True)
        window.profile_save_btn.click()
        window._on_calculate(land_on_chart=False)
        combo = window.remedy_partner_combo
        assert [combo.itemText(i) for i in range(combo.count())] == [
            "None (no marriage remedies)", "Ravi  (Person)"]
        seen = {}

        def fake_marriage(cd, partner):
            seen["partner"] = partner
            return []
        monkeypatch.setattr(rem, "compute_marriage_remedies", fake_marriage)
        window._on_remedies_compute()
        assert "partner" not in seen  # None picked: no marriage remedies
        combo.setCurrentIndex(1)
        window._on_remedies_compute()
        p = seen["partner"]
        assert p.birth_date.year == 1970 and p.sex == "Female"
        assert abs(p.latitude - 13.0827) < 1e-6

    def test_compare_picks_another_profile_as_b(self, window):
        from PyQt6.QtCore import QDate, QTime
        _fill(window, "Ravi")
        window.profile_save_btn.click()
        ravi = window._current_profile_id
        # A second profile (a male, different date and place).
        window._start_new_profile()
        window.name_input.setText("Sita")
        window.date_input.setDate(QDate(1985, 11, 2))
        window.time_input.setTime(QTime(6, 15, 30))
        window.tz_input.setText("+0100")
        window.lat_input.setText("45.4100")
        window.lon_input.setText("11.8800")
        window.sex_male.setChecked(True)
        window.profile_save_btn.click()
        sita = window._current_profile_id
        combo = window.cmp_profile_combo
        # Chart A is Sita: only the other profile is offered.
        assert [combo.itemText(i) for i in range(combo.count())] == [
            "Manual entry", "Ravi  (Person)"]
        window._load_profile(sita)
        window._on_calculate(land_on_chart=False)
        combo.setCurrentIndex(1)
        combo.activated.emit(1)
        assert window.cmp_date.date() == QDate(1970, 4, 4)
        assert window.cmp_time.time() == QTime(17, 48, 20)
        assert window.cmp_tz.text() == "+0530"
        assert window.cmp_lat.text() == "13.0827"
        cd_b = window.cmp_chart_b.chart_data
        assert cd_b is not None and cd_b.sex == "Female"  # Ravi's own
        assert window.cmp_b_label.text().startswith("B — Ravi · 1970-04-04")
        # Editing B by hand goes back to Manual entry.
        window.cmp_lat.textEdited.emit("13.1")
        assert combo.currentIndex() == 0
        assert window._cmp_profile is None
        # Loading Ravi as A removes Ravi from the B list.
        window._load_profile(ravi)
        assert [combo.itemText(i) for i in range(combo.count())] == [
            "Manual entry", "Sita  (Person)"]

    def test_delete_removes_from_sidebar(self, window, auto_yes):
        _fill(window)
        window.profile_save_btn.click()
        window.profile_delete_btn.click()
        assert len(auto_yes) == 1
        assert window.profile_list.count() == 0
        assert window.profile_delete_btn.isHidden()
        assert ps.find_profile("Ravi") is None

    def test_save_without_name_prompts(self, window, monkeypatch):
        from PyQt6.QtWidgets import QInputDialog
        monkeypatch.setattr(QInputDialog, "getText",
                            lambda *a, **k: ("Prompted", True))
        _fill(window, "")
        window.profile_save_btn.click()
        assert window.name_input.text() == "Prompted"
        assert _names(window) == ["Prompted"]

    def test_missing_fields_warn_instead_of_saving(self, window,
                                                   monkeypatch):
        from PyQt6.QtWidgets import QMessageBox
        warned = []
        monkeypatch.setattr(QMessageBox, "warning",
                            lambda *a, **k: warned.append(a))
        _fill(window)
        window.lat_input.clear()
        window.profile_save_btn.click()
        assert warned and window.profile_list.count() == 0

    def test_nav_fits_without_scrolling(self, window):
        window.resize(1200, 800)
        window.show()
        assert window.nav_list.verticalScrollBar().maximum() == 0


# ── Profile types ───────────────────────────────────────────────────────

class TestProfileTypes:
    def test_types_offered(self):
        labels = [t.label for t in ps.PROFILE_TYPES]
        assert labels == ["Person", "Partnership", "Home", "Organization",
                          "Product", "Nation"]
        assert [t.moment for t in ps.PROFILE_TYPES] == [
            "Physical birth", "Solemnization or signing", "Griha Pravesha",
            "Incorporation", "Initial launch", "Founding or independence"]
        assert len({t.key for t in ps.PROFILE_TYPES}) == len(labels)

    @pytest.mark.parametrize("key, label", [
        ("partnership", "Partnership"), ("HOME", "Home"), ("product", "Product"),
        ("", "Person"), (None, "Person"), ("bogus", "Person"),
        # keys saved by the first version of profile types
        ("individual", "Person"), ("country", "Nation"),
        ("marriage", "Partnership"),
    ])
    def test_lookup_defaults_to_person(self, key, label):
        assert ps.profile_type(key).label == label

    def test_type_round_trips(self):
        pid = ps.save_profile(_ravi(name="India", type="nation",
                                    sex="Male"))
        got = ps.get_profile(pid)
        assert got.type == "nation" and not got.is_individual
        assert got.sex == ""  # sex only applies to individuals

    def test_legacy_rows_are_individuals(self):
        from jhora.core.database import get_db
        pid = ps.save_profile(_ravi())
        get_db().execute("UPDATE charts SET profile_type = '' WHERE id = ?",
                         (pid,))
        assert ps.get_profile(pid).type == ps.INDIVIDUAL


def _set_type(w, key):
    w.profile_type_combo.setCurrentIndex(
        w.profile_type_combo.findData(key))


class TestProfileTypeGui:
    def test_type_row_first_and_default_individual(self, window):
        assert window.profile_type_combo.currentData() == ps.INDIVIDUAL
        assert window._birth_form.isRowVisible(window._sex_row)
        assert window.name_input.placeholderText() == "Person's name"

    def test_non_individual_hides_sex_and_relabels(self, window):
        _set_type(window, "organization")
        assert not window._birth_form.isRowVisible(window._sex_row)
        assert window.name_input.placeholderText() == "Organization name"
        assert window.time_input.toolTip() == \
            "Local time of the incorporation"
        assert window.profile_moment_lbl.text() == \
            "Chart moment: Incorporation"
        _set_type(window, "home")
        assert window.date_input.toolTip() == "Local date of the Griha Pravesha"
        assert window._form_sex() == ""
        _set_type(window, ps.INDIVIDUAL)
        assert window._birth_form.isRowVisible(window._sex_row)

    def test_save_and_reload_keeps_type(self, window):
        _fill(window, "Acme Corp")
        _set_type(window, "organization")
        window._on_profile_save()
        _set_type(window, ps.INDIVIDUAL)
        from PyQt6.QtCore import Qt
        item = window.profile_list.findItems(
            "Acme Corp", Qt.MatchFlag.MatchContains)[0]
        window._on_profile_selected(item)
        assert window.profile_type_combo.currentData() == "organization"
        assert ps.find_profile("Acme Corp").sex == ""
        # Planner speaks about the chart, not "you".
        assert window.daily_planner.greeting.text().count(",") == 0
        assert "for Acme Corp" in window.daily_planner.headline.text()

    def test_sidebar_plain_list_with_one_type(self, window):
        _fill(window, "Ravi")
        window._on_profile_save()
        _fill(window, "Sita")
        window._on_profile_save()
        assert _names(window) == ["Ravi", "Sita"]

    def test_sidebar_groups_by_type(self, window):
        from PyQt6.QtCore import Qt
        for name, key in (("Zed", ps.INDIVIDUAL), ("India", "nation"),
                          ("Acme", "organization"), ("Ann", ps.INDIVIDUAL),
                          ("Ravi & Sita", "partnership"), ("Villa", "home"),
                          ("Widget", "product")):
            _fill(window, name)
            _set_type(window, key)
            window._on_profile_save()
        assert [n.strip() for n in _names(window)] == [
            "PEOPLE", "Ann", "Zed", "PARTNERSHIPS", "Ravi & Sita", "HOMES",
            "Villa", "ORGANIZATIONS", "Acme", "PRODUCTS", "Widget",
            "NATIONS", "India"]
        header = window.profile_list.item(0)
        assert header.flags() == Qt.ItemFlag.NoItemFlags
        window._on_profile_selected(header)  # ignored, no crash
        assert "Nation" in window.profile_list.item(12).toolTip()

    def test_browse_load_restores_type(self, window):
        from jhora.io.jhd_parser import load_chart_from_db
        pid = ps.save_profile(_ravi(name="Wedding", type="partnership"))
        window._fill_form_from_saved_chart(load_chart_from_db(pid))
        assert window.profile_type_combo.currentData() == "partnership"


def test_first_version_type_keys_still_load():
    """Rows saved as 'individual' / 'country' read as Person / Nation, and
    are rewritten with the new key on the next save."""
    from jhora.core.database import get_db
    pid = ps.save_profile(_ravi(name="Old"))
    get_db().execute("UPDATE charts SET profile_type = 'country' "
                     "WHERE id = ?", (pid,))
    p = ps.get_profile(pid)
    assert p.type == "nation"
    ps.save_profile(p)
    row = get_db().execute("SELECT profile_type FROM charts WHERE id = ?",
                           (pid,)).fetchone()
    assert row[0] == "nation"


def test_sidebar_plus_starts_a_new_profile():
    from PyQt6.QtWidgets import QApplication
    from jhora.io import profiles as ps
    from jhora.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])  # noqa: F841
    win = MainWindow()
    try:
        win.name_input.setText("Tester")
        win._on_profile_save()
        pid = win._current_profile_id
        assert pid is not None
        win.nav_list.setCurrentRow(3)  # somewhere else
        win.profile_add_btn.click()
        assert win.nav_list.currentRow() == 1  # Birth
        assert win.name_input.text() == ""
        assert win._current_profile_id is None
        assert win.profile_list.currentItem() is None
        assert ps.get_profile(pid) is not None  # nothing deleted
        win.name_input.setText("Second")
        win._on_profile_save()
        assert {p.name for p in ps.list_profiles()} == {"Tester", "Second"}
    finally:
        win.close()
        win.deleteLater()


def test_partnership_covers_business_and_marriage():
    t = ps.profile_type("partnership")
    assert t.label == "Partnership" and t.plural == "Partnerships"
    assert "Business partnerships" in t.description
    assert "marriages" in t.description


def test_saved_marriage_profiles_become_partnerships():
    from jhora.core import database as db
    pid = ps.save_profile(_ravi(name="Wedding", type="partnership"))
    conn = db.get_db()
    conn.execute("UPDATE charts SET profile_type = 'marriage' WHERE id = ?",
                 (pid,))
    conn.commit()
    assert ps.get_profile(pid).type == "partnership"  # read-side map
    db._ensure_profile_columns(conn)  # what opening the DB runs
    row = conn.execute("SELECT profile_type FROM charts WHERE id = ?",
                       (pid,)).fetchone()
    assert row[0] == "partnership"
