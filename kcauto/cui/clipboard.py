"""Copy text to the system clipboard (no Textual here, so it can be tested alone).

Why not only OSC 52 (``App.copy_to_clipboard``)? Many terminals ignore it silently (macOS Terminal.app, iTerm2 without
"applications may access the clipboard", some multiplexer set-ups): nothing is reported, the clipboard keeps its old
content, and a "copied" message would be a lie. So the native clipboard tool of the platform is tried first; OSC 52 stays
as an additional route for the case where the program runs on another machine (ssh), where no native tool can help.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from typing import Callable, Mapping, Optional

TIMEOUT = 3  # seconds a clipboard tool may take


def _commands(
    platform: str, env: Mapping[str, str], which: Callable[[str], Optional[str]]
) -> list[tuple[list[str], str]]:
    """Candidate (command, input encoding) pairs for this platform, best first; only tools that exist."""
    found: list[tuple[list[str], str]] = []

    def add(command: list[str], encoding: str = "utf-8") -> None:
        if which(command[0]):
            found.append((command, encoding))

    if platform == "darwin":
        add(["pbcopy"])
    elif platform.startswith("win") or platform == "cygwin":
        add(["clip"], "utf-16")  # clip reads UTF-16 with a BOM correctly, UTF-8 is mangled
    else:
        if env.get("WAYLAND_DISPLAY"):
            add(["wl-copy"])
        if env.get("DISPLAY"):
            add(["xclip", "-selection", "clipboard"])
            add(["xsel", "--clipboard", "--input"])
        add(["clip.exe"], "utf-16")  # WSL: the Windows clipboard
    return found


def copy_native(
    text: str,
    *,
    platform: str | None = None,
    env: Mapping[str, str] | None = None,
    which: Callable[[str], Optional[str]] = shutil.which,
    run: Callable[..., object] = subprocess.run,
) -> Optional[str]:
    """Put ``text`` on the system clipboard with a native tool. Returns the tool's name, or None if none worked."""
    for command, encoding in _commands(
        platform or sys.platform, os.environ if env is None else env, which
    ):
        data = text.replace("\n", "\r\n") if encoding == "utf-16" else text
        payload = data.encode(encoding)  # "utf-16" writes the BOM
        try:
            # DEVNULL for the output: xclip / wl-copy stay alive in the background and would keep a pipe open
            run(
                command,
                input=payload,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=TIMEOUT,
                check=True,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        return command[0]
    return None


def preview(text: str, limit: int = 36) -> str:
    """First line of ``text``, shortened, to show the user what was really copied."""
    first = text.strip().splitlines()[0].strip() if text.strip() else ""
    return first if len(first) <= limit else first[: limit - 1] + "…"
