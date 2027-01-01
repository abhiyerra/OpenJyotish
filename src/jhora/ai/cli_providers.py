"""Registry of AI providers that run a local command-line tool.

Each backend module (``claude_cli``, ``codex_cli``) exposes the same
surface: ``PROVIDER``, ``MODELS``, ``CONTEXT_TOKENS``, ``DEFAULT_TIMEOUT``,
``find_binary()``, ``not_installed_message()``, ``stream_chat()`` and
``health_check()``. Callers ask :func:`get` instead of checking provider
names, so a new CLI backend only needs a module and an entry here.
"""

from types import ModuleType
from typing import Dict, Optional

from jhora.ai import claude_cli, codex_cli

BACKENDS: Dict[str, ModuleType] = {
    claude_cli.PROVIDER: claude_cli,
    codex_cli.PROVIDER: codex_cli,
}

#: Human label of the binary each provider runs (for UI hints).
BINARY_NAMES = {claude_cli.PROVIDER: "claude", codex_cli.PROVIDER: "codex"}


def get(provider: Optional[str]) -> Optional[ModuleType]:
    """The backend module for a CLI provider, or None for HTTP providers."""
    return BACKENDS.get((provider or "").strip())


def is_cli(provider: Optional[str]) -> bool:
    return get(provider) is not None
