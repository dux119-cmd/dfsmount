"""Run user-configured shell hooks. A failing hook raises HookError."""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

_BUILTIN_PREFIX = "builtin:"
_HOOKS_DIR = Path(__file__).resolve().parent / "hooks"


class HookError(RuntimeError):
    pass


def _resolve_builtin(token: str) -> str:
    if not token.startswith(_BUILTIN_PREFIX):
        return token
    return str(_HOOKS_DIR / token.removeprefix(_BUILTIN_PREFIX))


def run_hook(commands: str | list[str] | None, *args: Path) -> None:
    if not commands:
        return
    for command in [commands] if isinstance(commands, str) else commands:
        _run_one(command, *args)


def _run_one(command: str, *args: Path) -> None:
    argv = shlex.split(command)
    if not argv:
        return
    argv[0] = _resolve_builtin(argv[0])
    argv += [str(arg) for arg in args]

    try:
        result = subprocess.run(argv, check=False)
    except OSError as exc:
        raise HookError(f"hook {command!r} failed to run: {exc}") from exc
    if result.returncode != 0:
        raise HookError(f"hook {command!r} exited {result.returncode}")
