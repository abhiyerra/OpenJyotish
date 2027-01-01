"""Tests for the OpenAI Codex CLI provider (``codex exec`` subprocess).

A fake ``codex`` script stands in for the real binary (via
JHORA_CODEX_BIN), so these run offline and never spend a model call.
"""

import json
import os
import stat
import sys

import pytest

from jhora.ai import cli_providers, codex_cli
from jhora.ai.engine import PROVIDERS, AiConfig, AiEngine


def _fake_codex(tmp_path, body: str, name="codex"):
    script = tmp_path / name
    script.write_text(f"#!{sys.executable}\n{body}\n")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return str(script)


# Mirrors the real `codex exec --json` event stream (codex-cli 0.154).
_OK = r'''
import json, os, sys
args = sys.argv[1:]
if args == ["--version"]:
    print("codex-cli 9.9.9"); sys.exit(0)
prompt = sys.stdin.read()
with open(os.environ["FAKE_CODEX_LOG"], "w") as fh:
    json.dump({"argv": args, "stdin": prompt, "cwd": os.getcwd()}, fh)
def ev(obj):
    print(json.dumps(obj), flush=True)
ev({"type": "thread.started", "thread_id": "t1"})
ev({"type": "turn.started"})
%ITEMS%
ev({"type": "turn.completed", "usage": {"input_tokens": 10}})
'''


def _items(*texts, extra=""):
    lines = [f'ev({{"type": "item.completed", "item": {{"id": "i{n}", '
             f'"type": "agent_message", "text": {json.dumps(t)}}}}})'
             for n, t in enumerate(texts)]
    return "\n".join(lines) + ("\n" + extra if extra else "")


@pytest.fixture
def log(tmp_path, monkeypatch):
    path = tmp_path / "log.json"
    monkeypatch.setenv("FAKE_CODEX_LOG", str(path))
    return path


def _install(tmp_path, monkeypatch, items):
    path = _fake_codex(tmp_path, _OK.replace("%ITEMS%", items))
    monkeypatch.setenv("JHORA_CODEX_BIN", path)
    return path


# ── prompt / command ─────────────────────────────────────────────────────

class TestPromptAndCommand:
    def test_system_goes_on_top_of_single_turn(self):
        p = codex_cli.messages_to_prompt([
            {"role": "system", "content": "SYS"},
            {"role": "user", "content": "What is my lagna?"}])
        assert p.startswith(codex_cli._PREAMBLE)
        assert "INSTRUCTIONS:\nSYS" in p
        assert p.rstrip().endswith("What is my lagna?")

    def test_multi_turn_transcript_ends_with_latest(self):
        p = codex_cli.messages_to_prompt([
            {"role": "user", "content": "Q1"},
            {"role": "assistant", "content": "A1"},
            {"role": "user", "content": "Q2"}])
        assert "User: Q1" in p and "Assistant: A1" in p
        assert p.rstrip().endswith("Q2")
        assert "INSTRUCTIONS" not in p

    def test_command_is_locked_down(self):
        cmd = codex_cli.build_command("codex", "/tmp/w", "gpt-x")
        assert cmd[:2] == ["codex", "exec"]
        for flag in ("--json", "--skip-git-repo-check", "--ephemeral"):
            assert flag in cmd
        assert cmd[cmd.index("--sandbox") + 1] == "read-only"
        assert cmd[cmd.index("-C") + 1] == "/tmp/w"
        assert cmd[cmd.index("--model") + 1] == "gpt-x"
        assert cmd[-1] == "-"  # prompt on stdin

    @pytest.mark.parametrize("model", ["", "default", "  "])
    def test_default_model_omits_flag(self, model):
        assert "--model" not in codex_cli.build_command("codex", "/w", model)


# ── stream_chat ──────────────────────────────────────────────────────────

def test_answer_returned_and_emitted(tmp_path, monkeypatch, log):
    _install(tmp_path, monkeypatch, _items("Sun in Leo."))
    tokens = []
    out = codex_cli.stream_chat(
        [{"role": "system", "content": "SYS"},
         {"role": "user", "content": "Where is the Sun?"}],
        model="gpt-x", on_token=tokens.append)
    assert out == "Sun in Leo." and tokens == ["Sun in Leo."]
    seen = json.loads(log.read_text())
    assert "INSTRUCTIONS:\nSYS" in seen["stdin"]
    assert "--model" in seen["argv"] and "gpt-x" in seen["argv"]
    # Ran inside the empty temp workdir it was pointed at, now removed.
    workdir = seen["argv"][seen["argv"].index("-C") + 1]
    assert os.path.realpath(seen["cwd"]) == os.path.realpath(workdir)
    assert not os.path.exists(workdir)


def test_last_agent_message_is_the_answer(tmp_path, monkeypatch, log):
    _install(tmp_path, monkeypatch,
             _items("Let me think about this.", "Mars in Aries."))
    assert codex_cli.stream_chat(
        [{"role": "user", "content": "q"}]) == "Mars in Aries."


def test_non_message_items_ignored(tmp_path, monkeypatch, log):
    extra = ('ev({"type": "item.completed", "item": {"id": "r", '
             '"type": "reasoning", "text": "hidden"}})')
    _install(tmp_path, monkeypatch, _items("Answer.", extra=extra))
    assert codex_cli.stream_chat([{"role": "user", "content": "q"}]) == \
        "Answer."


def test_turn_failed_reports_error(tmp_path, monkeypatch, log):
    extra = ('ev({"type": "turn.failed", "error": {"message": '
             '"usage limit reached"}}); sys.exit(1)')
    _install(tmp_path, monkeypatch, extra)
    tokens = []
    out = codex_cli.stream_chat([{"role": "user", "content": "q"}],
                                on_token=tokens.append)
    assert "could not generate a reply" in out
    assert "usage limit reached" in out and tokens == [out]


def test_error_event_reports_error(tmp_path, monkeypatch, log):
    _install(tmp_path, monkeypatch,
             'ev({"type": "error", "message": "not logged in"})')
    assert "not logged in" in codex_cli.stream_chat(
        [{"role": "user", "content": "q"}])


def test_nonzero_exit_without_answer_uses_stderr(tmp_path, monkeypatch):
    path = _fake_codex(tmp_path, "import sys\nsys.stdin.read()\n"
                       "sys.stderr.write('boom: bad flag')\nsys.exit(2)")
    monkeypatch.setenv("JHORA_CODEX_BIN", path)
    out = codex_cli.stream_chat([{"role": "user", "content": "q"}])
    assert "boom: bad flag" in out


def test_timeout(tmp_path, monkeypatch):
    path = _fake_codex(tmp_path, "import sys, time\nsys.stdin.read()\n"
                       "time.sleep(30)")
    monkeypatch.setenv("JHORA_CODEX_BIN", path)
    out = codex_cli.stream_chat([{"role": "user", "content": "q"}],
                                timeout=1)
    assert "timed out" in out


def test_missing_binary(monkeypatch, tmp_path):
    monkeypatch.setenv("JHORA_CODEX_BIN", str(tmp_path / "nope"))
    tokens = []
    out = codex_cli.stream_chat([{"role": "user", "content": "q"}],
                                on_token=tokens.append)
    assert "was not found" in out and tokens == [out]
    assert codex_cli.find_binary() is None


def test_health_check(tmp_path, monkeypatch, log):
    _install(tmp_path, monkeypatch, _items("x"))
    info = codex_cli.health_check()
    assert info["ok"] and info["version"] == "codex-cli 9.9.9"
    assert "default" in info["models"]
    monkeypatch.setenv("JHORA_CODEX_BIN", str(tmp_path / "nope"))
    assert not codex_cli.health_check()["ok"]


# ── wiring ───────────────────────────────────────────────────────────────

def test_registry():
    assert cli_providers.get("codex-cli") is codex_cli
    assert cli_providers.is_cli("claude-cli")
    assert not cli_providers.is_cli("ollama")
    assert cli_providers.BINARY_NAMES["codex-cli"] == "codex"


def test_engine_routes_through_codex(tmp_path, monkeypatch, log):
    _install(tmp_path, monkeypatch, _items("Engine answer."))
    assert PROVIDERS["codex-cli"] == {"base_url": "",
                                      "default_model": "default"}
    eng = AiEngine(AiConfig(provider="codex-cli", model="default"))
    assert eng._cli is codex_cli and eng._is_claude_cli
    assert eng._chat_completion([{"role": "user", "content": "q"}]) == \
        "Engine answer."
    assert eng.detect_context_length() == codex_cli.CONTEXT_TOKENS
    assert [m["id"] for m in eng.catalog_detail()] == ["default"]
    res = eng.resolve_model()
    assert res["status"] == "ok" and "codex CLI" in res["message"]
    health = eng.health_check()
    assert health["ok"] and health["model"] == "default"


def test_engine_resolve_when_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("JHORA_CODEX_BIN", str(tmp_path / "nope"))
    eng = AiEngine(AiConfig(provider="codex-cli"))
    assert eng.resolve_model()["status"] == "offline"


def test_teacher_routes_through_codex(tmp_path, monkeypatch, log):
    from jhora.ai.teacher import AiTeacher
    _install(tmp_path, monkeypatch, _items("Teacher answer."))
    t = AiTeacher(provider="codex-cli", base_url="", model="default")
    assert t._stream([{"role": "user", "content": "q"}]) == "Teacher answer."


def test_embeddings_fall_back_to_auto():
    from jhora.ai.embeddings import _detect_provider
    prov, _ = _detect_provider("codex-cli", "")
    assert prov != "codex-cli"


def test_gui_provider_fields(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841
    from jhora.ui.main_window import MainWindow
    w = MainWindow()
    try:
        items = [w.ai_provider.itemText(i)
                 for i in range(w.ai_provider.count())]
        assert "codex-cli" in items
        w.ai_provider.setCurrentText("codex-cli")
        assert not w.ai_base_url.isEnabled()
        assert "`codex` CLI" in w.ai_base_url.placeholderText()
        assert [w.ai_model.itemText(i)
                for i in range(w.ai_model.count())] == ["default"]
        w.ai_provider.setCurrentText("claude-cli")
        assert "`claude` CLI" in w.ai_base_url.placeholderText()
        w.ai_provider.setCurrentText("ollama")
        assert w.ai_base_url.isEnabled()
    finally:
        w.close()
        w.deleteLater()
