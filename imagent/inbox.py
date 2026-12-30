"""Sending saved files to a workspace's Inbox, and saying what came of it. Standard library only."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from . import cli
from .cli import ImagentError


def add_args(workspace: str) -> list[str]:
    """inbox add, reading the paths from stdin (`-`): a big batch would overrun Windows' command line."""
    return ["inbox", "add", "--workspace", workspace, "-"]


def add(workspace: str, paths: Sequence[str], run: Callable[..., Any] = cli.run) -> str:
    """Sends the files to the workspace's Inbox and returns a line saying what happened to them."""
    workspace = workspace.strip()
    if not workspace:
        raise ImagentError(
            "usage", "No workspace is named.",
            "Type the name of the workspace whose Inbox gets the images, as Imagent shows it.")

    try:
        result = run(add_args(workspace), input="\n".join(paths) + "\n")
    except ImagentError as e:
        if e.code != "workspace_not_found":
            raise
        raise ImagentError(e.code, e.message, _workspaces_hint(run) or e.hint, e.details) from None
    return describe(workspace, result)


def _workspaces_hint(run: Callable[..., Any]) -> str | None:
    """The names to choose from, in place of Imagent's hint: a command to type is no help inside ComfyUI."""
    try:
        names = [item["name"] for item in run(["workspaces", "list"])["items"]]
    except ImagentError:
        return None  # The wrong name is the error to show, not this.
    return "Workspaces in this Imagent: " + ", ".join(names) if names else None


def describe(workspace: str, result: dict) -> str:
    """One line from an inbox.add result: every path is in exactly one of its five lists."""
    # Files this node has just saved are full paths of PNGs, so these mean something is wrong.
    refused = [*result.get("notFiles", []), *result.get("unsupported", [])]
    if refused:
        raise ImagentError(
            "not_sent", f"Imagent could not take {_count(len(refused), 'file')} into its Inbox: " + ", ".join(refused))

    parts = []
    if added := len(result.get("added", [])):
        parts.append(f"{_count(added, 'image')} sent to the Inbox of {workspace}")
    if already := len(result.get("already", [])):
        parts.append(f"{_count(already, 'image')} already in its Inbox")
    if in_workspace := len(result.get("inWorkspace", [])):
        parts.append(f"{_count(in_workspace, 'image')} already in {workspace}")
    return "; ".join(parts) + "." if parts else "Nothing was sent."


def _count(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"
