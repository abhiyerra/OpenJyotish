"""Tests for the uv setup, launcher and Linux release packaging."""

import os
import tomllib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(name):
    with open(os.path.join(REPO, name)) as fh:
        return fh.read()


def _exists(name):
    return os.path.exists(os.path.join(REPO, name))


class TestUv:
    def test_lockfile_is_tracked_next_to_pyproject(self):
        assert _exists("uv.lock")
        lock = _read("uv.lock")
        assert 'name = "jyotishraksa"' in lock

    def test_dev_group_provides_pytest(self):
        project = tomllib.loads(_read("pyproject.toml"))
        dev = project["dependency-groups"]["dev"]
        assert any(d.startswith("pytest") for d in dev)

    def test_pytest_finds_repo_tools_package(self):
        # `uv run pytest` (unlike `python -m pytest`) does not put the
        # repo root on sys.path; tests import tools/.
        project = tomllib.loads(_read("pyproject.toml"))
        assert "." in project["tool"]["pytest"]["ini_options"]["pythonpath"]

    def test_pip_era_files_are_gone(self):
        for name in ("requirements.txt", "install.sh", "install.bat",
                     "run.bat", "make_release.sh"):
            assert not _exists(name), name


class TestLauncher:
    def test_run_sh_uses_uv_and_gui_command(self):
        text = _read("run.sh")
        assert "uv run jyotishraksa gui" in text
        assert "--gui" not in text
        assert os.access(os.path.join(REPO, "run.sh"), os.X_OK)


class TestWorkflows:
    def test_ci_runs_the_suite_through_uv(self):
        yml = _read(".github/workflows/ci.yml")
        assert "astral-sh/setup-uv" in yml
        assert "uv sync --locked" in yml
        assert "uv run pytest" in yml
        assert "pip install" not in yml

    def test_binaries_are_linux_only(self):
        yml = _read(".github/workflows/build-binaries.yml")
        assert "runs-on: ubuntu-latest" in yml
        for gone in ("windows-latest", "Inno Setup", ".exe",
                     "Windows-portable", "pip install"):
            assert gone not in yml, gone
        assert "Linux-x86_64.tar.gz" in yml and "Linux-amd64.deb" in yml

    def test_binaries_workflow_creates_the_release(self):
        # release.yml (the Windows source zip) is gone; the binaries job
        # must create the GitHub release before attaching to it.
        assert not _exists(".github/workflows/release.yml")
        yml = _read(".github/workflows/build-binaries.yml")
        assert "gh release create" in yml

    def test_pypi_builds_with_uv(self):
        yml = _read(".github/workflows/publish-pypi.yml")
        assert "uv build" in yml and "pip install" not in yml


class TestBundle:
    def test_no_windows_packaging(self):
        assert not _exists("packaging/windows")
        spec = _read("packaging/jyotishraksa.spec")
        assert "win32" not in spec

    def test_frozen_bundle_includes_glyph_fonts(self):
        fonts = os.path.join(REPO, "src", "jhora", "ui", "assets", "fonts")
        names = os.listdir(fonts)
        assert "ZodiacFontFREE.ttf" in names
        assert any(n.lower().startswith("ofl") for n in names)
        spec = _read("packaging/jyotishraksa.spec")
        assert "ui\", \"assets" in spec or 'ui/assets' in spec

    def test_bundle_names_gui_and_cli(self):
        spec = _read("packaging/jyotishraksa.spec")
        assert 'name="jyotishraksa"' in spec  # the bundle folder
        # The GUI binary has its own name, so the CLI is plain
        # "jyotishraksa" everywhere without a case-insensitive clash.
        assert 'name="jyotishraksa-gui"' in spec
        assert 'cli_name = "jyotishraksa"' in spec
        assert 'name="jyotishraksa.app"' in spec
