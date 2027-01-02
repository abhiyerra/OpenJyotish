"""GUI populate tests — exercises every MainWindow populate method.

Uses QApplication with offscreen platform so it runs without a display.
Catches ALL attribute errors, unpacking errors, NameErrors etc. in one run.
"""

import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import datetime
import pytest
from PyQt6.QtWidgets import QApplication

from jhora.ui.main_window import MainWindow
from jhora.charts.chart import ChartBuilder
from jhora.types.graha import Graha


@pytest.fixture(scope="module")
def _qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app


@pytest.fixture(scope="module")
def main_window(_qapp):
    return MainWindow()


@pytest.fixture(scope="module")
def chart():
    b = ChartBuilder()
    return b.build(1973, 3, 13, 13.0 + 55 / 60.0, 45.41, 11.88, tz="+0100")


# ── Each test calls one MainWindow populate method ──

def test_populate_consolidated(main_window, chart):
    main_window.chart_data = chart
    main_window._populate_consolidated(chart)


def test_populate_cons_planet_table(main_window, chart):
    main_window._populate_cons_planet_table(chart)


def test_populate_cons_natal_panel(main_window, chart):
    main_window._populate_cons_natal_panel(chart)


def test_populate_cons_ashtakavarga(main_window, chart):
    main_window._populate_cons_ashtakavarga(chart)


def test_populate_dashboard(main_window, chart):
    main_window._populate_dashboard(chart)


def test_populate_arudha_table(main_window, chart):
    main_window._populate_arudha_table(chart)


def test_populate_shadbala_table(main_window, chart):
    main_window._populate_shadbala_table(chart)


def test_populate_ashtakavarga_table(main_window, chart):
    main_window._populate_ashtakavarga_table(chart)


def test_populate_transit_table(main_window, chart):
    main_window._populate_transit_table(chart)
    assert main_window.tr_sade_table.rowCount() > 0


def test_populate_tithi_pravesha(main_window, chart):
    main_window._populate_tithi_pravesha(chart)


def test_populate_progressions(main_window, chart):
    main_window._populate_progressions(chart)


def test_dasa_timeline(main_window, chart):
    main_window.dasa_timeline.set_chart(chart)


# ── AI Settings tab tests ──

def test_ai_settings_widgets(main_window):
    """Settings → AI has the provider config."""
    assert hasattr(main_window, 'ai_provider')
    assert hasattr(main_window, 'ai_model')
    assert hasattr(main_window, 'ai_check_btn')


def test_ai_chat_and_teacher_removed(main_window):
    """AI & Learn (AI Chat, AI Teacher) is gone from the window."""
    labels = [main_window.nav_list.item(i).text()
              for i in range(main_window.nav_list.count())]
    assert not any(t.endswith("AI & Learn") for t in labels)
    for attr in ("ai_output", "ai_ask_btn", "teach_output", "teach_btn"):
        assert not hasattr(main_window, attr), attr


def test_ai_settings_provider_defaults(main_window):
    """Provider defaults to the local Claude Code CLI (no server URL)."""
    assert main_window.ai_provider.currentText() == "claude-cli"
    assert main_window.ai_model.currentText() == "default"
    assert main_window.ai_base_url.text() == ""
    assert not main_window.ai_base_url.isEnabled()


def test_ai_settings_provider_change(main_window):
    """Changing provider updates model."""
    main_window.ai_provider.setCurrentText("ollama")
    assert main_window.ai_model.currentText() != ""


def test_ai_model_combo_has_loaded_fallback(main_window):
    """Model combo offers the safe 'loaded' fallback first, then slate."""
    from jhora.ai.engine import SUPPORTED_MODELS
    items = [main_window.ai_model.itemText(i)
             for i in range(main_window.ai_model.count())]
    assert items[0] == "loaded"
    for preset in SUPPORTED_MODELS:
        assert preset["match"] in items


def test_ai_status_exists(main_window):
    """Provider status widgets exist on Settings → AI."""
    assert hasattr(main_window, 'ai_provider')
    assert hasattr(main_window, 'ai_status')


def test_old_provider_widgets_removed(main_window):
    """Old Settings tab provider widgets don't exist (restored to Chat tab)."""
    assert not hasattr(main_window, 'ai_settings_provider')


# ── Dasa tab option widgets ──

def test_dasa_option_widgets_exist(main_window):
    """Dasa tab has seed/sesham/year controls."""
    assert hasattr(main_window, 'dasa_seed_combo')
    assert hasattr(main_window, 'dasa_sesham_combo')
    assert hasattr(main_window, 'dasa_year_combo')


def test_dasa_seed_defaults_to_moon(main_window):
    assert main_window.dasa_seed_combo.currentText() == "Moon"


def test_dasa_sesham_defaults_to_moon(main_window):
    assert main_window.dasa_sesham_combo.currentText().startswith("Moon")


def test_dasa_year_defaults_to_solar(main_window):
    assert main_window.dasa_year_combo.currentText() == "Solar"


def test_dasa_options_build(main_window):
    """_dasa_options maps dropdown text to DasaOptions correctly."""
    opts = main_window._dasa_options()
    assert opts.start_variation == "moon"
    assert opts.sesham_method == "moon"
    assert opts.year_definition == "solar"


def test_dasa_options_respect_selection(main_window):
    main_window.dasa_seed_combo.setCurrentText("Lagna")
    main_window.dasa_sesham_combo.setCurrentText("Full (120yr cycle)")
    main_window.dasa_year_combo.setCurrentText("Tithi")
    opts = main_window._dasa_options()
    assert opts.start_variation == "lagna"
    assert opts.sesham_method == "full"
    assert opts.year_definition == "tithi"


def test_update_dasa_text_with_options(main_window, chart):
    """Full dasa text render with custom seed does not crash."""
    main_window.chart_data = chart
    main_window.dasa_seed_combo.setCurrentText("Sun")
    main_window._update_dasa_text()
    assert main_window.dasa_text.toPlainText() != ""


# ── User's Special Lagna (USL) widgets ──

def test_usl_widgets_exist(main_window):
    assert hasattr(main_window, 'usl_planet_combo')
    assert hasattr(main_window, 'usl_factor_spin')
    assert hasattr(main_window, 'usl_reverse_cb')
    assert hasattr(main_window, 'usl_apply_btn')


def test_usl_planet_default_jupiter(main_window):
    assert main_window.usl_planet_combo.currentText() == "Ju"


def test_usl_apply_populates_table(main_window, chart):
    main_window.chart_data = chart
    main_window.usl_planet_combo.setCurrentText("Ju")
    main_window.usl_factor_spin.setValue(9.0)
    main_window._apply_usl()
    assert main_window._usl_lon is not None
    assert main_window._usl_config is not None
    from jhora.calc.special_lagnas import user_special_lagna_name
    assert user_special_lagna_name(main_window._usl_config) == "Ju9"
    # The USL row should be visible in the table
    found = False
    for row in range(main_window.cons_planet_table.rowCount()):
        item = main_window.cons_planet_table.item(row, 0)
        if item and item.text() == "Ju9":
            found = True
            break
    assert found


def test_cons_table_has_classic_special_lagnas(main_window, chart):
    main_window.chart_data = chart
    main_window._populate_cons_planet_table(chart)
    cols = [main_window.cons_planet_table.item(r, 0).text()
            for r in range(main_window.cons_planet_table.rowCount())
            if main_window.cons_planet_table.item(r, 0)]
    for name in ["Bhrigu Bindu", "Indu Lagna", "Varnada Lagna",
                 "Pranapada Lagna", "Vighati Lagna", "Upapada Lagna",
                 "Bhava Lagna", "Hora Lagna", "Ghati Lagna", "Sree Lagna"]:
        assert name in cols, f"missing {name} in consolidated table"


def test_muhurta_choghadiya_button_shows_slots(main_window):
    """The Choghadiya button on the Muhurta tab populates a 16-row table."""
    main_window._get_muhurta_inputs = lambda: (
        datetime.datetime(2026, 9, 3), 5.5, 22.5726, 88.3639,
    )
    main_window._on_muhurta_choghadiya()
    assert main_window.muhurta_table.rowCount() == 16, (
        "Choghadiya table should have 16 rows (8 day + 8 night)"
    )
    headers = [main_window.muhurta_table.horizontalHeaderItem(i).text()
               for i in range(main_window.muhurta_table.columnCount())]
    assert "Slot" in headers and "Rating" in headers and "Lord" in headers
    # First row should be a Day slot, row 9 a Night slot
    assert main_window.muhurta_table.item(0, 2).text() == "Day"
    assert main_window.muhurta_table.item(8, 2).text() == "Night"
    assert headers[0] == "Date"


def test_muhurta_adjuncts_button_shows_windows_and_grades(main_window, chart):
    """The Adjuncts button renders windows/segments and native Bala grades."""
    previous_chart = main_window.chart_data
    main_window.chart_data = chart
    main_window._get_muhurta_inputs = lambda: (
        datetime.datetime(2026, 9, 16), 5.5, 13.0827, 80.2707,
    )
    try:
        main_window._on_muhurta_adjuncts()
        headers = [main_window.muhurta_table.horizontalHeaderItem(i).text()
                   for i in range(main_window.muhurta_table.columnCount())]
        assert headers == ["Date", "Item", "Start", "End", "Detail"]
        items = [main_window.muhurta_table.item(row, 1).text()
                 for row in range(main_window.muhurta_table.rowCount())]
        assert "Sunrise" in items
        assert "DurMuhurta1" in items
        assert "Varjya1" in items
        assert any(item.startswith("Panchaka ") for item in items)
        detail = main_window.muhurta_detail.toPlainText()
        assert "Chandra Bala:" in detail
        assert "Tara Bala:" in detail
        assert "saved birth chart Moon" in detail
    finally:
        main_window.chart_data = previous_chart


def test_populate_remedies(main_window):
    main_window._on_remedies_compute()
    assert main_window.remedy_table.rowCount() > 0
    assert "Ishta Devata" in main_window.remedy_deity.text()


def test_dasa_chart_entry_view(main_window, chart):
    main_window.chart_data = chart
    main_window._update_dasa_text()
    assert main_window.dasa_chart_table.rowCount() > 0
    assert len(main_window._dasa_chart_paths) == \
        main_window.dasa_chart_table.rowCount()
    main_window._on_dasa_chart_activated(0, 0)
    assert "Entry:" in main_window.dasa_entry_summary.text()
    assert main_window.dasa_entry_table.rowCount() == 7


def test_packed_toggle_compacts_widgets(main_window):
    main_window._on_packed_toggle(True)
    assert main_window.chart_widget.compact
    assert main_window.cons_chart.compact
    assert main_window.cons_navamsa.compact
    main_window._on_packed_toggle(False)
    assert not main_window.chart_widget.compact
    assert not main_window.cons_chart.compact
    assert not main_window.cons_navamsa.compact


def test_two_chart_styles(main_window):
    from jhora.ui.chart_widget import ChartStyle
    main_window.cons_style_combo.setCurrentText("North Indian")
    assert main_window.cons_chart.chart_style == ChartStyle.NORTH_INDIAN
    assert main_window.cons_navamsa.chart_style == ChartStyle.NORTH_INDIAN
    main_window.cons_two_styles.setChecked(True)
    main_window.cons_navamsa_style_combo.setCurrentText("East Indian")
    assert main_window.cons_navamsa.chart_style == ChartStyle.EAST_INDIAN
    assert main_window.cons_chart.chart_style == ChartStyle.NORTH_INDIAN
    main_window.cons_two_styles.setChecked(False)
    assert main_window.cons_navamsa.chart_style == ChartStyle.NORTH_INDIAN


def test_chart_widget_paints_both_modes(main_window, chart):
    w = main_window.chart_widget
    w.set_chart_data(chart)
    w.show()
    w.set_compact(True)
    w.grab()
    w.set_compact(False)
    w.grab()


def test_nodes_combo_defaults_mean(main_window):
    assert main_window.nodes_combo.currentText() == "mean"
    main_window.nodes_combo.setCurrentText("true")
    assert main_window.nodes_combo.currentText() == "true"


def test_tajaka_yogas_table(main_window, chart):
    main_window.chart_data = chart
    main_window._on_tajaka_find()
    assert main_window.taj_yoga_table.rowCount() > 0


def test_chalit_method_combo(main_window, chart):
    assert main_window.chalit_method_combo.currentText() == "default"
    main_window.chart_data = chart
    main_window.chalit_method_combo.setCurrentText("sripati")
    main_window._update_house_table()


def test_points_tab_populate(main_window, chart):
    main_window.chart_data = chart
    main_window._populate_points_tab(chart)
    assert main_window.pts_upagraha_table.rowCount() >= 5
    assert main_window.pts_sphuta_table.rowCount() >= 9
    assert main_window.pts_special_table.rowCount() == 6
    assert main_window.pts_maitri_table.rowCount() == 7
    from jhora.calc.learning import (marana_karaka_sthana, vaiseshikamsas)
    assert (main_window.pts_vaiseshika_table.rowCount()
            == len(vaiseshikamsas(chart)) == 7)
    # Fixture chart has no marana placements → placeholder row.
    assert marana_karaka_sthana(chart) == []
    assert main_window.pts_marana_table.rowCount() == 1
    # Fixture chart has no wars → placeholder row.
    assert main_window.pts_yuddha_table.rowCount() == 1
    # Argala rows match the engine output.
    from jhora.calc.argala import argala_all
    _lsi = int(chart.ascendant // 30) % 12
    _n = len(argala_all(
        {g: (int(chart.planet(g).longitude // 30) - _lsi) % 12 + 1
         for g in Graha if g in chart.planets}))
    assert main_window.pts_argala_table.rowCount() == _n
    assert main_window.pts_omens_table.rowCount() == 3
    assert main_window.pts_avakahada_table.rowCount() == 7
    assert main_window.pts_drishti_table.rowCount() == 9


def test_mundane_asta_udaya(main_window, chart):
    main_window.chart_data = chart
    main_window.mun_year.setText("2026")
    main_window._on_mundane_compute()
    assert "Asta-Udaya 2026" in main_window.mun_asta_label.text()
    assert main_window.mun_asta_table.rowCount() == 3
    planets = {main_window.mun_asta_table.item(r, 0).text()
               for r in range(3)}
    assert planets == {"Venus", "Jupiter"}


def test_chakra_tab_populate(main_window, chart):
    from jhora.calc.chakras import sarvatobhadra_vedha
    main_window.chart_data = chart
    main_window._populate_chakra_tab(chart)
    assert main_window.ch_grid.rowCount() == 9
    assert main_window.ch_grid.columnCount() == 9
    assert main_window.ch_grid.columnWidth(0) >= 80
    assert main_window.ch_grid.rowHeight(0) >= 52
    ref = main_window.ch_ref_combo.currentIndex()
    assert (main_window.ch_vedha_table.rowCount()
            == len(sarvatobhadra_vedha(ref)))
    assert "Kota Chakra" in main_window.ch_kota_text.toPlainText()
    # Re-render paths: reference change + transit overlay toggle.
    main_window.ch_ref_combo.setCurrentIndex(0)
    assert (main_window.ch_vedha_table.rowCount()
            == len(sarvatobhadra_vedha(0)))
    main_window.ch_transit_check.setChecked(False)
    main_window.ch_transit_check.setChecked(True)
    assert (main_window.ch_vedha_table.rowCount()
            == len(sarvatobhadra_vedha(0)))


def test_birthdata_page_and_landing(main_window):
    assert main_window.nav_list.item(0).text().endswith("Dashboard")
    assert main_window.nav_list.item(1).text().endswith("Birth")
    assert main_window.page_stack.count() == 6
    assert main_window.chart_widget is not None
    main_window._on_calculate()
    assert main_window.chart_data is not None
    assert main_window.nav_list.currentRow() == 1
    assert main_window.birth_tabs.currentIndex() == main_window.chart_view_tab


def test_varga_table_vargottama_column(main_window, chart):
    main_window.chart_data = chart
    main_window._on_varga_show()
    assert main_window.varga_table.columnCount() == 6
    assert main_window.varga_table.rowCount() > 0


def test_calendar_tab_populate(main_window, chart):
    import datetime as _dt
    main_window.chart_data = chart
    main_window.cal_lat.setText("18.63")
    main_window.cal_lon.setText("77.2")
    main_window.cal_tz.setText("+0530")
    main_window.cal_month_combo.setCurrentIndex(8)  # September
    main_window.cal_year_spin.setValue(2026)
    main_window._refresh_calendar()
    assert len(main_window.cal_cells) == 30
    assert main_window.cal_grid.columnCount() == 7
    # Click the first filled cell → detail renders with limbs.
    (r, c), _d = sorted(main_window.cal_cells.items())[0]
    main_window._on_calendar_cell(r, c)
    detail = main_window.cal_detail.toPlainText()
    assert "Nakshatra" in detail and "Rahu" in detail
    # Adjuncts path + month navigation keep working.
    main_window.cal_adjuncts_check.setChecked(True)
    main_window._on_calendar_cell(r, c)
    assert "Varjya" in main_window.cal_detail.toPlainText()
    main_window._shift_calendar(1)
    assert main_window.cal_month_combo.currentIndex() == 9
    assert len(main_window.cal_cells) == 31
    today = _dt.date.today()
    main_window.cal_month_combo.setCurrentIndex(today.month - 1)
    main_window.cal_year_spin.setValue(today.year)
    main_window._refresh_calendar()


def test_compare_tab(main_window, chart):
    from PyQt6.QtCore import QDate, QTime
    main_window.chart_data = chart
    main_window.cmp_chart_a.set_chart_data(chart)
    # Known-good A inputs, then copy A → B and compare.
    main_window.date_input.setDate(QDate(1973, 3, 13))
    main_window.time_input.setTime(QTime(13, 55))
    main_window.tz_input.setText("+0100")
    main_window.lat_input.setText("45.41")
    main_window.lon_input.setText("11.88")
    main_window._on_compare_copy_a()
    assert main_window.cmp_lat.text() == "45.41"
    main_window._on_compare()
    assert main_window.cmp_chart_a.chart_data is chart
    assert main_window.cmp_chart_b.chart_data is not None
    assert main_window.cmp_b_label.text().startswith("B — ")
    # Shared toggles propagate to both compare widgets.
    main_window.packed_toggle.setChecked(True)
    assert main_window.cmp_chart_a.compact
    assert main_window.cmp_chart_b.compact
    main_window.packed_toggle.setChecked(False)
    assert not main_window.cmp_chart_a.compact
    main_window._on_style_changed("North Indian")
    from jhora.ui.chart_widget import ChartStyle
    assert (main_window.cmp_chart_b.chart_style
            == ChartStyle.NORTH_INDIAN)


def test_dasa_text_sandhi(main_window, chart):
    main_window.chart_data = chart
    main_window._update_dasa_text()
    text = main_window.dasa_text.toPlainText()
    assert "Sandhi junctions (10% rule)" in text
    assert "→" in text
    assert "Chidra (final bhukti)" in text
    # Running-branch table and entry output size to content.
    assert main_window.dasa_chart_table.rowCount() > 5
    assert main_window.dasa_chart_table.minimumHeight() > 200
    main_window._on_dasa_chart_activated(0, 0)
    assert main_window.dasa_entry_table.rowCount() == 7
    assert main_window.dasa_entry_table.minimumHeight() > 150
    assert "Entry:" in main_window.dasa_entry_summary.text()


def test_tajaka_tables_fit_content(main_window, chart):
    main_window.chart_data = chart
    main_window._on_tajaka_find()
    for attr in ("taj_chart_table", "taj_harsha_table",
                 "taj_patyayini_table", "taj_mudda_table",
                 "taj_yoga_table", "tp_table", "prog_table"):
        table = getattr(main_window, attr)
        assert table.rowCount() >= 3, attr
        assert table.minimumHeight() > 100, attr


def test_settings_page_holds_ai_settings(main_window):
    """AI settings live on the Settings page, the last sidebar item."""
    labels = [main_window.nav_list.item(i).text()
              for i in range(main_window.nav_list.count())]
    assert labels[-1].endswith("Settings")
    settings = main_window.page_stack.widget(len(labels) - 1)
    assert settings is main_window.settings_tabs
    assert [settings.tabText(i) for i in range(settings.count())] == [
        "AI", "Knowledge", "Ephemeris"]
    assert not any(t.endswith("Tools") for t in labels)


def test_ai_provider_survives_restart(_qapp):
    """Every Settings → AI choice comes back on the next run."""
    from jhora.ui.main_window import MainWindow
    first = MainWindow()
    try:
        first.ai_provider.setCurrentText("lmstudio")
        first.ai_model.setCurrentText("qwen/qwen3.5-9b")
        first.ai_base_url.setText("http://192.0.2.7:1234/v1")
        first.ai_base_url.editingFinished.emit()
        first.ai_preferred.setText("qwen/qwen3.5-9b")
        first.ai_preferred.editingFinished.emit()
        first.ai_ctx.setValue(16384)
        first.ai_temp.setValue(0.5)
    finally:
        first.close()
        first.deleteLater()
    second = MainWindow()
    try:
        assert second.ai_provider.currentText() == "lmstudio"
        assert second.ai_model.currentText() == "qwen/qwen3.5-9b"
        assert second.ai_base_url.text() == "http://192.0.2.7:1234/v1"
        assert second.ai_base_url.isEnabled()
        assert second.ai_preferred.text() == "qwen/qwen3.5-9b"
        assert second.ai_ctx.value() == 16384
        assert second.ai_temp.value() == 0.5
        second.ai_provider.setCurrentText("codex-cli")
    finally:
        second.close()
        second.deleteLater()
    third = MainWindow()
    try:
        assert third.ai_provider.currentText() == "codex-cli"
        assert third.ai_model.currentText() == "default"
        assert third.ai_base_url.text() == ""
        assert not third.ai_base_url.isEnabled()
        assert third.ai_ctx.value() == 16384  # kept across provider switch
    finally:
        third.close()
        third.deleteLater()


def test_ai_tuning_garbled_prefs_fall_back(_qapp):
    from jhora.core.database import set_preference
    from jhora.ui.main_window import MainWindow
    set_preference("ai_ctx", "lots")
    set_preference("ai_temp", "")
    set_preference("ai_provider", "gone-provider")
    w = MainWindow()
    try:
        assert w.ai_ctx.value() == 8192 and w.ai_temp.value() == 0.2
        assert w.ai_provider.currentText() == "claude-cli"
    finally:
        w.close()
        w.deleteLater()


def test_reading_tab_lives_on_birth_data(main_window):
    """Reading moved from AI & Learn to a tab on the Birth Data page."""
    labels = [main_window.nav_list.item(i).text()
              for i in range(main_window.nav_list.count())]
    birth = main_window.page_stack.widget(1)
    assert birth is main_window.birth_tabs
    assert [birth.tabText(i) for i in range(birth.count())] == [
        "Birth", "Reading", "Interpretation", "Chart", "Planets",
        "Houses && Chalit", "Nakshatras", "Varga", "Strengths", "Yogas",
        "Remedies", "Compare"]
    assert birth.widget(6) is main_window.nakshatra_page
    assert birth.widget(2) is main_window.interpretation
    assert not any(t.endswith("Strengths") for t in labels)
    st = main_window.strengths_tabs
    assert birth.widget(8).isAncestorOf(st)
    assert birth.widget(8).isAncestorOf(main_window.strength_summary)
    assert [st.tabText(i) for i in range(st.count())] == [
        "Shadbala", "Arudha && Karaka", "Ashtakavarga"]
    assert not any(t.endswith("Chart & Varga") for t in labels)
    assert birth.widget(4).isAncestorOf(main_window.planet_table)
    assert birth.widget(4).isAncestorOf(main_window.planet_summary)
    assert birth.widget(5).isAncestorOf(main_window.house_summary)
    assert birth.widget(9).isAncestorOf(main_window.yoga_summary)
    assert birth.widget(10).isAncestorOf(main_window.remedy_partner_combo)
    assert birth.widget(11).isAncestorOf(main_window.cmp_profile_combo)
    assert birth.widget(0).isAncestorOf(main_window.int_output)


def test_reading_is_written_automatically(main_window):
    """No Style menu or Generate button: calculating writes the reading."""
    assert not hasattr(main_window, "int_style_combo")
    assert not hasattr(main_window, "int_generate_btn")
    main_window._on_calculate(land_on_chart=False)
    text = main_window.int_output.toPlainText()
    assert "=== Planetary Placements ===" in text
    assert "=== Lagna Analysis ===" in text


def test_new_profile_shows_the_form_tab(main_window):
    main_window.birth_tabs.setCurrentIndex(1)
    main_window.profile_add_btn.click()
    assert main_window.nav_list.currentRow() == 1
    assert main_window.birth_tabs.currentIndex() == 0


def test_dashboard_holds_the_reports(main_window):
    """Reports merged into Dashboard: Daily first, the overview last, and
    Dashboard sits above Birth Data in the sidebar."""
    labels = [main_window.nav_list.item(i).text()
              for i in range(main_window.nav_list.count())]
    assert not any(t.endswith("Reports") for t in labels)
    dash = main_window.page_stack.widget(0)
    assert dash is main_window.dashboard_tabs
    assert [dash.tabText(i) for i in range(dash.count())] == [
        "Daily Horoscope", "Monthly Horoscope", "Yearly Horoscope",
        "TL;DR"]
    assert dash.widget(3) is main_window.tldr
    assert dash.widget(0) is main_window.daily_planner
    # The old Dashboard overview is now Transits → Upcoming, first.
    tr = main_window.transit_tabs
    assert main_window.page_stack.widget(3) is tr
    assert [tr.tabText(i) for i in range(tr.count())][:3] == [
        "Upcoming", "Transits", "Wheel"]
    assert tr.widget(0).isAncestorOf(main_window.dash_now)
    mu = main_window.muhurta_tabs
    names = [mu.tabText(i) for i in range(mu.count())]
    assert names[0] == "Muhurta" and "Remedies" not in names


def test_starts_on_birth_data(_qapp):
    w = MainWindow()
    try:
        assert w.nav_list.currentRow() == 1
        assert w.page_stack.currentWidget() is w.birth_tabs
    finally:
        w.close()
        w.deleteLater()


def test_special_is_now_muhurta(main_window):
    labels = [main_window.nav_list.item(i).text()
              for i in range(main_window.nav_list.count())]
    assert any(t.endswith("Muhurta") for t in labels)
    assert not any(t.endswith("Special") for t in labels)


def _natal_panel(main_window, *args, **kw):
    cd = ChartBuilder().build(*args, **kw)
    main_window._populate_cons_natal_panel(cd)
    return dict(line.split(":", 1) for line in
                main_window.cons_natal_panel.toPlainText().splitlines()
                if ":" in line)


def test_natal_panel_vedic_day_and_purnima_amavasya(main_window):
    # 4 Apr 1970 was a Saturday; 17:48 is after sunrise.
    p = _natal_panel(main_window, 1970, 4, 4, 17.8, 13.08, 80.27,
                     tz="+0530")
    assert p["Vedic Day"].strip() == "Saturday"
    assert p["Tithi"].strip().startswith("Krishna Chaturdashi")
    # Before sunrise the Vedic day is still the previous day.
    p = _natal_panel(main_window, 1970, 4, 4, 4.5, 13.08, 80.27,
                     tz="+0530")
    assert p["Vedic Day"].strip() == "Friday"
    # Hours before the full moon of 23 Apr 2024: Shukla 15 = Purnima.
    p = _natal_panel(main_window, 2024, 4, 23, 12.0, 13.08, 80.27,
                     tz="+0530")
    assert p["Tithi"].strip().startswith("Purnima")
    # Hours before the new moon of 8 Apr 2024: Krishna 15 = Amavasya.
    p = _natal_panel(main_window, 2024, 4, 8, 12.0, 13.08, 80.27,
                     tz="+0530")
    assert p["Tithi"].strip().startswith("Amavasya")
