"""Tests for frozen-runtime paths (no PyInstaller run needed)."""

import sys

import pytest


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
        assert d.name in ("jyotishraksa", "JyotishRaksa", "OpenJyotish")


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


def _names(tmp_path):
    return sorted(p.name for p in tmp_path.iterdir())


def test_new_name_when_nothing_exists(monkeypatch, tmp_path):
    paths = _fake_home(monkeypatch, tmp_path)
    assert paths.user_data_dir() == tmp_path / "jyotishraksa"
    assert paths.migrate_legacy_data_dir() == tmp_path / "jyotishraksa"
    assert _names(tmp_path) == []  # nothing to move


@pytest.mark.parametrize("legacy", ["OpenJyotish", "JyotishRaksa"])
def test_legacy_folder_is_read_then_moved(monkeypatch, tmp_path, legacy):
    paths = _fake_home(monkeypatch, tmp_path)
    old = tmp_path / legacy
    (old / "ephe").mkdir(parents=True)
    (old / "jhora.db").write_text("db")
    assert paths.user_data_dir() == old  # still readable before the move
    assert paths.migrate_legacy_data_dir() == tmp_path / "jyotishraksa"
    assert _names(tmp_path) == ["jyotishraksa"]  # exact lowercase name
    new = tmp_path / "jyotishraksa"
    assert (new / "jhora.db").read_text() == "db" and (new / "ephe").is_dir()
    assert paths.user_data_dir() == new


def test_newest_legacy_name_wins(monkeypatch, tmp_path):
    paths = _fake_home(monkeypatch, tmp_path)
    (tmp_path / "OpenJyotish").mkdir()
    (tmp_path / "JyotishRaksa").mkdir()
    (tmp_path / "JyotishRaksa" / "marker").write_text("x")
    paths.migrate_legacy_data_dir()
    assert (tmp_path / "jyotishraksa" / "marker").exists()


def test_existing_new_folder_wins(monkeypatch, tmp_path):
    paths = _fake_home(monkeypatch, tmp_path)
    (tmp_path / "jyotishraksa").mkdir()
    (tmp_path / "OpenJyotish").mkdir()
    assert paths.user_data_dir() == tmp_path / "jyotishraksa"
    paths.migrate_legacy_data_dir()
    assert (tmp_path / "OpenJyotish").exists()  # never overwritten
