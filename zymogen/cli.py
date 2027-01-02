"""Runs zymogen-cli and reads the JSON it prints.

Standard library only, so the tests run without ComfyUI. The CLI is a thin client of the Zymogen
that is running: it prints one envelope on stdout, {"apiVersion": 1, "ok": true, "data": ...} or
"ok": false and an "error" of {code, message, hint, details}, for success and failure alike.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import Any

API_VERSION = 1

# The CLI starts a windowless Zymogen when none is running and waits up to 30 seconds for it
# (HostClient.StartTimeout); an update may then open the database first. Two minutes covers both
# without leaving a graph hanging on a CLI that never answers.
TIMEOUT_SECONDS = 120

# Without it, every run flashes a console window over ComfyUI's on Windows.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_INSTALL_HINT = "Install the app from curiousthings.ai, or set ZYMOGEN_CLI to the path of its command line."


class ZymogenError(Exception):
    """An error the CLI answered with, or one met reaching it. Its text is what a node shows."""

    def __init__(self, code: str, message: str, hint: str | None = None, details: Mapping[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.details = dict(details or {})

    # Zymogen's message already carries any suggestions ("Did you mean ...?"), so they are not repeated.
    def __str__(self) -> str:
        return f"{self.message}\n{self.hint}" if self.hint else self.message


def find_cli(
    environ: Mapping[str, str] = os.environ,
    which: Callable[[str], str | None] = shutil.which,
    exists: Callable[[str], bool] = os.path.lexists,
) -> list[str]:
    """The command that runs zymogen-cli: ZYMOGEN_CLI, Zymogen's alias, PATH, then Personal's alias."""
    configured = environ.get("ZYMOGEN_CLI", "").strip().strip('"')
    if configured:
        if not exists(configured):
            raise ZymogenError(
                "cli_not_found", f"ZYMOGEN_CLI names a file that is not there: {configured}",
                "Point ZYMOGEN_CLI at the app's command line, or remove it to use the one the app installs.")
        return [configured]

    # The package's alias lives in WindowsApps and outlives the versioned install folder
    # (McpSetup.Command). It is a reparse point, which lexists sees and exists may not.
    local = environ.get("LOCALAPPDATA", "")
    for name in ("zymogen-cli", "zymogen-personal"):
        alias = os.path.join(local, "Microsoft", "WindowsApps", name + ".exe")
        if local and exists(alias):
            return [alias]
        found = which(name)
        if found:
            return [found]

    raise ZymogenError("cli_not_found", "The app's command line was not found.", _INSTALL_HINT)


def run(
    args: Sequence[str],
    cli: Sequence[str] | None = None,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    timeout: float = TIMEOUT_SECONDS,
    input: str | None = None,
) -> Any:
    """Runs one command with --json and returns its data, or raises ZymogenError. input goes to its stdin."""
    command = [*(cli or find_cli()), *args, "--json"]
    try:
        completed = runner(
            command, input=input, capture_output=True, encoding="utf-8", errors="replace",
            timeout=timeout, creationflags=_NO_WINDOW if sys.platform == "win32" else 0)
    except FileNotFoundError:
        raise ZymogenError("cli_not_found", "The app's command line could not be started.", _INSTALL_HINT) from None
    except subprocess.TimeoutExpired:
        raise ZymogenError(
            "timeout", f"The app did not answer within {timeout:g} seconds.",
            "Open the app to see what it is waiting for.") from None

    return read_envelope(completed.stdout, completed.returncode, completed.stderr)


def read_envelope(stdout: str | None, exit_code: int, stderr: str | None = "") -> Any:
    """The data of a success envelope; an error envelope, or anything else, raises ZymogenError."""
    try:
        envelope = json.loads(stdout or "")
    except json.JSONDecodeError:
        said = (stderr or stdout or "").strip().splitlines()
        raise ZymogenError(
            "internal", f"The app's command line did not answer in JSON (exit code {exit_code}).",
            said[-1] if said else None) from None

    if not isinstance(envelope, dict) or envelope.get("apiVersion") != API_VERSION:
        raise ZymogenError(
            "api_version", "This app speaks a different version of its command line than this node.",
            "Update the Curious Things nodes in ComfyUI, or the app.")

    if envelope.get("ok"):
        return envelope.get("data")

    error = envelope.get("error") or {}
    raise ZymogenError(
        error.get("code", "internal"),
        error.get("message", f"The app's command line failed (exit code {exit_code})."),
        error.get("hint"), error.get("details"))
