#!/usr/bin/env python3
"""Claude Code PreToolUse hook: stop agents from starting the kcauto bot.

kcauto clicks a real game window and plays on a live account, so an agent must
never start it (see AGENTS.md). This hook reads the Bash tool call on stdin and
denies commands that would start the bot:

- python kcauto ..., python kcauto/__main__.py ..., python -m kcauto ...
- the packed binary kcauto_custom[.exe]
- kcauto_cui (source or packed) with --autostart

`--help` / `-h` on its own is still allowed, as AGENTS.md lists it as safe.
"""

import json
import os
import re
import shlex
import sys

HELP_ARGS = {"--help", "-h"}
BOT_SCRIPTS = ("kcauto", "kcauto/__main__.py")
SHELLS = {"sh", "bash", "zsh", "dash"}
WRAPPERS = {"env", "nohup", "exec", "time", "sudo", "setsid", "timeout", "uv"}
HEREDOC = re.compile(r"(?<!<)<<(-?)(?!<)\s*['\"]?(\w+)['\"]?")
SEPARATORS = re.compile(r"\|\||&&|[;|&\n]|\$\(|`|\(|\)")


def norm(path):
    path = path.replace("\\", "/").rstrip("/")
    while path.startswith("./"):
        path = path[2:]
    return path


def is_python(token):
    return re.fullmatch(r"(.*/)?(python|py)(\d+(\.\d+)*)?(\.exe)?", token) is not None


def only_help(args):
    """True if args ask for help and nothing else (no args means "run")."""
    return bool(args) and all(a in HELP_ARGS for a in args)


def check_tokens(tokens):
    """Return a reason string if these tokens start the bot, else None."""
    # Drop leading VAR=value assignments and wrapper commands (with their
    # options, e.g. `timeout 5`, `env -i`).
    in_wrapper = False
    while tokens:
        t = tokens[0]
        if re.fullmatch(r"\w+=.*", t) or os.path.basename(t) in WRAPPERS:
            in_wrapper = True
        elif t == "run" and len(tokens) > 1:
            pass
        elif in_wrapper and re.fullmatch(r"-.*|\d+(\.\d+)?[smhd]?", t):
            pass
        else:
            break
        tokens = tokens[1:]
    if not tokens:
        return None

    cmd = os.path.basename(norm(tokens[0]))
    args = tokens[1:]

    # bash <<< "...": check the here-string too.
    if cmd in SHELLS and "<<<" in args:
        idx = args.index("<<<")
        if idx + 1 < len(args):
            return check_command(args[idx + 1])

    # bash -c "...": check the inner script too.
    if cmd in SHELLS and "-c" in args:
        idx = args.index("-c")
        if idx + 1 < len(args):
            return check_command(" ".join(args[idx + 1 :]))

    # Packed binaries.
    if re.fullmatch(r"kcauto_custom(\.exe)?", cmd) and not only_help(args):
        return "starts the packed kcauto bot"
    if re.fullmatch(r"kcauto_cui(\.exe)?", cmd) and "--autostart" in args:
        return "starts kcauto_cui with --autostart"

    if not is_python(cmd):
        return None

    # Find the script (or -m module) python is asked to run.
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-m" and i + 1 < len(args):
            if args[i + 1] == "kcauto" and not only_help(args[i + 2 :]):
                return "starts the kcauto bot (python -m kcauto)"
            return None
        if a == "-c":
            return None
        if a in ("-X", "-W") and i + 1 < len(args):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        script = norm(a)
        rest = args[i + 1 :]
        if script in BOT_SCRIPTS or script.endswith(
            tuple("/" + b for b in BOT_SCRIPTS)
        ):
            if not only_help(rest):
                return "starts the kcauto bot"
        if script.endswith("kcauto_cui.py") and "--autostart" in rest:
            return "starts kcauto_cui with --autostart"
        return None
    return None


def strip_heredocs(command):
    """Split heredoc bodies out of a command.

    A heredoc fed to a program (gh pr create --body-file - <<EOF) is text, not
    shell code, so its body is dropped. A heredoc fed to a shell (bash <<EOF)
    is code, so its body is returned to be checked as well.
    """
    scripts = []
    out = []
    lines = command.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        m = HEREDOC.search(line)
        if not m:
            continue
        tag = m.group(2)
        body = []
        closed = False
        j = i
        while j < len(lines):
            end = lines[j].strip() if m.group(1) else lines[j]
            j += 1
            if end == tag:
                closed = True
                break
            body.append(lines[j - 1])
        if not closed:
            continue  # not a real heredoc: keep checking the lines as code
        i = j
        try:
            first = shlex.split(line[: m.start()].split("|")[-1].strip() or "x")[0]
        except ValueError:
            first = ""
        if os.path.basename(first) in SHELLS:
            scripts.append("\n".join(body))
    return "\n".join(out), scripts


def check_command(command):
    command, scripts = strip_heredocs(command)
    for script in scripts:
        reason = check_command(script)
        if reason:
            return reason
    for segment in SEPARATORS.split(command):
        segment = segment.strip()
        if not segment:
            continue
        try:
            tokens = shlex.split(segment, posix=True)
        except ValueError:
            # Unbalanced quotes, e.g. a `bash -c "a && b"` split above.
            tokens = [t.strip("\"'") for t in segment.split()]
        reason = check_tokens(tokens)
        if reason:
            return reason
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""
    reason = check_command(command)
    if reason:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        f"Blocked: this command {reason}. kcauto plays on a live "
                        "game account, so agents must not start it (AGENTS.md). "
                        "Only `python kcauto --help` is allowed. Ask the "
                        "maintainer to run it instead."
                    ),
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
