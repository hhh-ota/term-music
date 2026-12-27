"""Running AppleScript through ``osascript``."""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable

#: A function that runs an AppleScript source and returns its output.
Runner = Callable[[str], str]


class AppleScriptError(RuntimeError):
    """Raised when an AppleScript fails or cannot be run."""


_ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def quote(text: str) -> str:
    """Return ``text`` as an AppleScript string literal.

    User input (playlist names, search words) is always passed through this
    function so it can never break out of the string and run other commands.
    """
    return '"' + "".join(_ESCAPES.get(ch, ch) for ch in text) + '"'


def run_osascript(script: str, *, timeout: float = 10.0) -> str:
    """Run ``script`` with ``osascript`` and return its standard output."""
    if shutil.which("osascript") is None:
        raise AppleScriptError("osascript was not found: term-music needs macOS")
    try:
        result = subprocess.run(
            ["osascript", "-"],
            input=script,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise AppleScriptError(f"osascript timed out after {timeout:g}s") from exc
    if result.returncode != 0:
        message = result.stderr.strip() or f"osascript exited with status {result.returncode}"
        raise AppleScriptError(message)
    return result.stdout.rstrip("\n")
