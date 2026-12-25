"""Usage: python kcauto/kcauto_cui.py [--config PATH] [--template PATH] [--lang CODE] [--show-keys] [--autostart] [--debug-output]
       [--no-update-check] [--install-update ARCHIVE]

Run from the kcauto_custom project root: the CUI starts kcauto from the current working
directory (``./bin/kcauto_custom/kcauto_custom`` or ``python kcauto`` when running from source), like the old CUI.
kcauto reads its config via ``--cfg <config name without extension>``, so the file name
given to ``--config`` must be one kcauto can find (default configs/config_cui.json →
``--cfg config_cui``).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import i18n, keymap, prefs, updater
from .store import ConfigLoadError, ConfigStore

DEFAULT_CONFIG = "configs/config_cui.json"
DEFAULT_TEMPLATE = "template/configs/config_cui.json"


def _enter_project_root() -> None:
    """Packaged build: the launcher sits in the project root, so work from there whatever the shell's cwd is
    (config, data/, noro6 and ``bin/kcauto_custom`` are all found relative to it)."""
    if getattr(sys, "frozen", False):
        os.chdir(Path(sys.executable).resolve().parent)


def _wait_for_enter() -> None:
    """A window opened by a double click closes with the program; let the user read the message first."""
    if sys.stdin is not None and sys.stdin.isatty():
        try:
            input("\nPress Enter to close ")
        except (EOFError, KeyboardInterrupt):
            pass


def _install_update(root: Path, new: Path) -> int:
    """Install the unpacked release and tell the user to start the CUI again."""
    print("Installing the update, please do not close this window ...", flush=True)
    try:
        plan = updater.make_plan(root, new)
        updater.install(root, new, plan)
    except (updater.UpdateError, OSError) as exc:
        updater.discard(root)
        print(f"\n{exc}", file=sys.stderr)
        return 1
    for line in updater.result_lines(plan):
        print(line)
    rule = "=" * 62
    print(
        f"\n{rule}\n  kcauto_custom was updated to v{plan.new_version}\n"
        f"  It does NOT restart by itself: please start kcauto_cui again.\n{rule}"
    )
    return 0


def _install_archive(root: Path, archive: Path) -> int:
    if not updater.is_packaged():
        print("Only the packaged build can be updated; run git pull", file=sys.stderr)
        return 2
    try:
        updater.begin(root)
        new = updater.unpack(archive, root)
    except updater.UpdateError as exc:
        if not isinstance(exc, updater.UpdateBusy):
            updater.discard(root)
        print(exc, file=sys.stderr)
        return 1
    return _install_update(root, new)


def main(argv: list[str] | None = None) -> int:
    started_in = Path.cwd()
    _enter_project_root()
    parser = argparse.ArgumentParser(
        prog="kcauto_cui", description="kcauto_custom config editor and console"
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help=f"config file path (default {DEFAULT_CONFIG})",
    )
    parser.add_argument(
        "--template",
        default=DEFAULT_TEMPLATE,
        help=f"template file path (default {DEFAULT_TEMPLATE})",
    )
    parser.add_argument(
        "--lang",
        default=None,
        metavar="CODE",
        help=(
            "editor language: "
            + ", ".join(c for c, _ in i18n.available())
            + " (default en; or set KCAUTO_LANG, or press t on the dashboard)"
            if i18n.SWITCHING_ENABLED
            else argparse.SUPPRESS  # language switch disabled for now
        ),
    )
    parser.add_argument(
        "--show-keys",
        action="store_true",
        help="print every shortcut key (current and default) and exit",
    )
    parser.add_argument(
        "--autostart",
        action="store_true",
        help="start kcauto right after opening (off by default)",
    )
    parser.add_argument(
        "--debug-output",
        action="store_true",
        help="start in debug mode: kcauto is started with --debug-output "
        "(also remembered from the dashboard toggle)",
    )
    parser.add_argument(
        "--no-update-check",
        action="store_true",
        help="do not look for a new release on start-up "
        '(permanently: "update_check": false in configs/cui_prefs.json)',
    )
    parser.add_argument(
        "--install-update",
        metavar="ARCHIVE",
        help="install a downloaded release archive over this installation and exit",
    )
    args = parser.parse_args(argv)
    if i18n.SWITCHING_ENABLED and args.lang and i18n.normalize(args.lang) is None:
        print(
            f"Unknown language: {args.lang} (available: {', '.join(c for c, _ in i18n.available())})",
            file=sys.stderr,
        )
        return 2
    i18n.init(args.lang)
    # The shortcut keys must be loaded before anything that builds key bindings is imported.
    keys = keymap.init()
    if args.show_keys:
        print(keys.describe())
        for problem in keys.problems:
            print(f"warning: {problem}", file=sys.stderr)
        return 0

    root = Path.cwd()
    notes: tuple[str, ...] = ()
    if updater.is_packaged():
        try:
            if updater.recover(root):
                notes = ("The last update was interrupted; the old version is back",)
        except updater.UpdateError as exc:
            print(exc, file=sys.stderr)
            _wait_for_enter()
            return 4
    if args.install_update:
        return _install_archive(root, started_in / args.install_update)

    try:
        store = ConfigStore(args.config, args.template)
    except ConfigLoadError as exc:
        print(f"Cannot load config: {exc}", file=sys.stderr)
        return 2

    try:
        from .app import KcautoCui
        from .runner import Runner
    except ImportError as exc:
        print(
            f"Missing dependency: {exc}\nPlease run: pip install textual psutil",
            file=sys.stderr,
        )
        return 3

    debug = args.debug_output or prefs.load_bool("debug")
    runner = Runner(cwd=os.getcwd(), config_name=Path(args.config).stem, debug=debug)
    new = KcautoCui(
        store,
        runner,
        autostart=args.autostart,
        update_check=not args.no_update_check and prefs.load_bool("update_check", True),
        notes=notes,
    ).run()
    if new is None:
        return 0
    code = _install_update(root, new)
    _wait_for_enter()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
