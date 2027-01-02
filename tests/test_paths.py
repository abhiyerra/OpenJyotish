"""Tests for frozen-runtime paths (no PyInstaller run needed)."""

import sys


def test_not_frozen_by_default():
    from jhora.paths import is_frozen
    assert is_frozen() is False


def test_resource_path_dev():
    from jhora import paths
    p = paths.resource_path("jhcore", "ephe")
    assert str(p).endswith("jhcore/ephe")


def test_resource_path_frozen(monkeypatch):
    import jhora.paths as paths
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", "/tmp/fakebundle", raising=False)
    assert str(paths.resource_path("jhcore")) == "/tmp/fakebundle/jhcore"


def test_user_data_dir_frozen(monkeypatch, tmp_path):
    import jhora.paths as paths
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    if sys.platform == "win32":
        monkeypatch.setenv("APPDATA", str(tmp_path))
        assert str(paths.user_data_dir()).startswith(str(tmp_path))
    else:
        d = paths.user_data_dir()
        assert d.name in ("JyotishRaksa", "OpenJyotish")


def test_default_ephe_path_dev_only():
    from jhora.paths import default_ephe_path
    assert default_ephe_path() is None


def test_tzdata_available():
    import zoneinfo
    assert zoneinfo.ZoneInfo("Europe/Rome") is not None


def _fake_home(monkeypatch, tmp_path):
    import jhora.paths as paths
    monkeypatch.setattr(paths, "_data_base", lambda: tmp_path)
    return paths


def test_new_name_when_nothing_exists(monkeypatch, tmp_path):
    paths = _fake_home(monkeypatch, tmp_path)
    assert paths.user_data_dir() == tmp_path / "JyotishRaksa"
    assert paths.migrate_legacy_data_dir() == tmp_path / "JyotishRaksa"
    assert not (tmp_path / "JyotishRaksa").exists()  # nothing to move


def test_legacy_folder_is_read_then_moved(monkeypatch, tmp_path):
    paths = _fake_home(monkeypatch, tmp_path)
    old = tmp_path / "OpenJyotish"
    (old / "ephe").mkdir(parents=True)
    (old / "jhora.db").write_text("db")
    assert paths.user_data_dir() == old  # still readable before the move
    assert paths.migrate_legacy_data_dir() == tmp_path / "JyotishRaksa"
    new = tmp_path / "JyotishRaksa"
    assert (new / "jhora.db").read_text() == "db" and (new / "ephe").is_dir()
    assert not old.exists()
    assert paths.user_data_dir() == new


def test_existing_new_folder_wins(monkeypatch, tmp_path):
    paths = _fake_home(monkeypatch, tmp_path)
    (tmp_path / "OpenJyotish").mkdir()
    (tmp_path / "JyotishRaksa").mkdir()
    assert paths.user_data_dir() == tmp_path / "JyotishRaksa"
    paths.migrate_legacy_data_dir()
    assert (tmp_path / "OpenJyotish").exists()  # never overwritten
