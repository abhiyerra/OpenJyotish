"""OpenAI Codex CLI backend — runs ``codex exec`` as a subprocess.

Lets the AI tabs use the locally installed, already authenticated ``codex``
command-line tool (ChatGPT sign-in or OPENAI_API_KEY, whatever the user set
up with ``codex login``) instead of an OpenAI-compatible HTTP server. No API
key is handled by the app.

Codex is an agent, so it is run as tightly as the CLI allows: a read-only
sandbox in an empty temporary directory, no session files
(``--ephemeral``), and a prompt that asks for a direct answer with no
commands or file reads. ``codex exec`` has no system-prompt flag, so system
messages are placed at the top of the prompt. The prompt goes in on stdin
(chart anchors can exceed argv limits).

``codex exec --json`` reports the answer as whole ``agent_message`` items
rather than token deltas, so the reply reaches the GUI in one piece when
the model finishes.

Override the binary with the ``JHORA_CODEX_BIN`` environment variable.
"""

import json
import os
import shutil
import subprocess
import tempfile
import threading
from typing import Callable, List, Optional

PROVIDER = "codex-cli"

# "default" = whatever model the user's Codex config selects. The combo is
# editable, so any model name Codex accepts can be typed in.
MODELS = ("default",)

CONTEXT_TOKENS = 100_000  # prompt budget for compaction/truncation
DEFAULT_TIMEOUT = 300  # seconds

_PREAMBLE = ("Answer directly from the text below. Do not run commands, "
             "read or write files, or browse; everything you need is "
             "here. Reply with the answer only.")


def find_binary() -> Optional[str]:
    """Path to the ``codex`` executable, or None when not installed."""
    override = os.environ.get("JHORA_CODEX_BIN", "").strip()
    if override:
        return override if (os.path.isfile(override)
                            or shutil.which(override)) else None
    return shutil.which("codex")


def not_installed_message() -> str:
    return (
        "\n\n---\nThe OpenAI Codex CLI ('codex') was not found on PATH.\n\n"
        "Install it (https://developers.openai.com/codex/cli), run "
        "`codex login`, then try again. Set JHORA_CODEX_BIN to point at a "
        "non-standard install."
    )


def messages_to_prompt(messages: List[dict]) -> str:
    """Render OpenAI-style messages as one ``codex exec`` prompt.

    System messages become an instructions block at the top; a single user
    turn follows verbatim, a multi-turn thread as a labelled transcript
    ending with the latest user message.
    """
    system = "\n\n".join(m.get("content") or "" for m in messages
                         if m.get("role") == "system").strip()
    turns = [m for m in messages if m.get("role") != "system"]
    parts = [_PREAMBLE]
    if system:
        parts.append(f"INSTRUCTIONS:\n{system}")
    if len(turns) == 1 and turns[0].get("role") == "user":
        parts.append(turns[0].get("content") or "")
    else:
        lines = ["CONVERSATION SO FAR:"]
        for m in turns[:-1]:
            who = "User" if m.get("role") == "user" else "Assistant"
            lines.append(f"{who}: {m.get('content') or ''}")
        last = turns[-1].get("content") if turns else ""
        lines.append(f"\nReply to the user's latest message:\n\n{last or ''}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def build_command(binary: str, workdir: str, model: str = "") -> List[str]:
    cmd = [
        binary, "exec",
        "--json",  # JSONL events on stdout
        "--skip-git-repo-check",  # runs in an empty temp dir
        "--ephemeral",  # no session files
        "--sandbox", "read-only",
        "--color", "never",
        "-C", workdir,
    ]
    model = (model or "").strip()
    if model and model != "default":
        cmd += ["--model", model]
    cmd.append("-")  # prompt on stdin
    return cmd


def stream_chat(messages: List[dict], model: str = "",
                on_token: Optional[Callable[[str], None]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> str:
    """Run one completion through ``codex exec`` and return the answer.

    Same contract as the HTTP providers and ``claude_cli.stream_chat``:
    ``on_token`` receives the visible answer, and failures come back (and
    are emitted) as a readable message rather than raised.
    """
    def emit(text: str) -> str:
        if on_token and text:
            on_token(text)
        return text

    binary = find_binary()
    if not binary:
        return emit(not_installed_message())
    prompt = messages_to_prompt(messages)
    with tempfile.TemporaryDirectory(prefix="jhora-codex-") as workdir:
        cmd = build_command(binary, workdir, model)
        try:
            proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, encoding="utf-8",
                errors="replace", bufsize=1, cwd=workdir,
            )
        except OSError as e:
            return emit(f"\n\n---\nCould not start the Codex CLI: {e}")

        assert proc.stdin and proc.stdout and proc.stderr
        stdin, stdout, stderr_pipe = proc.stdin, proc.stdout, proc.stderr
        timed_out = threading.Event()

        def _kill():
            timed_out.set()
            proc.kill()

        timer = threading.Timer(timeout, _kill)
        timer.daemon = True
        timer.start()
        err_chunks: List[str] = []
        err_thread = threading.Thread(
            target=lambda: err_chunks.append(stderr_pipe.read() or ""),
            daemon=True)
        err_thread.start()

        messages_out: List[str] = []
        error = ""
        try:
            try:
                stdin.write(prompt)
                stdin.close()
            except (BrokenPipeError, OSError):
                pass
            for line in stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                kind = ev.get("type")
                if kind == "item.completed":
                    item = ev.get("item") or {}
                    if item.get("type") == "agent_message" and \
                            (item.get("text") or "").strip():
                        messages_out.append(item["text"])
                elif kind == "turn.failed":
                    err = ev.get("error") or {}
                    error = str(err.get("message") or err or "turn failed")
                elif kind == "error":
                    error = str(ev.get("message") or "error")
            proc.wait()
        finally:
            timer.cancel()
            err_thread.join(timeout=2)

    # An agent can narrate before answering; the last message is the reply.
    text = (messages_out[-1] if messages_out else "").strip()
    stderr = "".join(err_chunks).strip()
    if timed_out.is_set():
        msg = ("\n\n---\nThe Codex CLI timed out. Try a simpler question or "
               "a faster model.")
        if text:
            emit(text)
        emit(msg)
        return (text + msg) if text else msg
    if (error and not text) or (proc.returncode and not text):
        detail = error or stderr or f"exit code {proc.returncode}"
        msg = (f"\n\n---\nThe Codex CLI could not generate a reply: "
               f"{detail[:300]}\n\nCheck that `codex exec \"hi\"` works in a "
               f"terminal and that you are logged in (`codex login`).")
        emit(msg)
        return msg
    return emit(text)


def health_check(timeout: float = 15.0) -> dict:
    """Is the CLI installed and runnable? (Does not spend a model call.)"""
    binary = find_binary()
    if not binary:
        return {"ok": False, "error": "codex CLI not found on PATH — "
                                      "install Codex and run `codex login`"}
    try:
        out = subprocess.run([binary, "--version"], capture_output=True,
                             text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"ok": False, "error": f"codex CLI failed to run: {e}"}
    if out.returncode != 0:
        return {"ok": False, "error": (out.stderr or out.stdout
                                       or "codex --version failed")[:200]}
    version = (out.stdout or "").strip()
    return {"ok": True, "models": list(MODELS), "status": "ok",
            "model": "default", "available": list(MODELS),
            "message": f"Codex CLI {version} at {binary}",
            "version": version, "context_tokens": CONTEXT_TOKENS}
