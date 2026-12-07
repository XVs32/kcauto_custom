#!/usr/bin/env python3
"""Rename the ship switcher config keys to ship rotation in kcauto config files.

    ship_switcher.enabled  ->  ship_rotation.enabled
    ship_switcher.profile  ->  ship_rotation.profile
    ship_switcher.slots    ->  removed (the old per-slot rules cannot be converted;
                               the profile is set to akashi_repair when none is present)

Usage (from the repository root):
    python tools/migrate_ship_rotation_config.py             # configs/**/*.json and template/configs/*.json
    python tools/migrate_ship_rotation_config.py --dry-run   # only list what would change
    python tools/migrate_ship_rotation_config.py path/a.json path/b.json

The files are edited as text, so formatting, key order, comments-free JSON layout and line endings are kept.
"""

import argparse
import glob
import json
import re
import sys

DEFAULT_PROFILE = "akashi_repair"
RENAMES = {
    "ship_switcher.enabled": "ship_rotation.enabled",
    "ship_switcher.profile": "ship_rotation.profile",
}
# the value of ship_switcher.slots is a flat object of strings, so no nested braces
_SLOTS = r'"ship_switcher\.slots"\s*:\s*\{[^{}]*\}'


def _reject_duplicates(pairs):
    keys = [k for k, _ in pairs]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        raise ValueError(f"duplicate keys after migration: {sorted(dup)}")
    return dict(pairs)


def migrate_text(text):
    """Return (new_text, notes). Raises ValueError if the result would not be valid JSON."""
    notes = []
    if '"ship_switcher.' not in text:
        return text, notes

    original = text
    has_profile = '"ship_switcher.profile"' in text
    slots = re.search(_SLOTS, text)
    if slots:
        inner = slots.group(0).split("{", 1)[1].rsplit("}", 1)[0]
        had_rules = inner.strip() != ""
        if has_profile:
            # drop the entry together with one adjacent comma
            if re.search(r"," + r"\s*" + _SLOTS, text):
                text = re.sub(r"," + r"\s*" + _SLOTS, "", text, count=1)
            else:
                text = re.sub(_SLOTS + r"[ \t\r\n]*,?", "", text, count=1)
        else:
            text = re.sub(_SLOTS, f'"ship_rotation.profile": "{DEFAULT_PROFILE}"', text, count=1)
        if had_rules:
            notes.append(
                "ship_switcher.slots had rules: they were dropped. Akashi rules are now the "
                f"'{DEFAULT_PROFILE}' profile; anything custom has to be written as a profile."
            )
    for old, new in RENAMES.items():
        text = text.replace(f'"{old}"', f'"{new}"')

    json.loads(text, object_pairs_hook=_reject_duplicates)  # still valid, no duplicate keys
    return text, notes if text != original else []


def _default_files():
    files = set(glob.glob("configs/**/*.json", recursive=True))
    files |= set(glob.glob("template/configs/*.json"))
    return sorted(files)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    changed = 0
    for path in args.files or _default_files():
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        try:
            new_text, notes = migrate_text(text)
        except ValueError as exc:
            print(f"SKIPPED {path}: {exc}", file=sys.stderr)
            continue
        if new_text == text:
            continue
        changed += 1
        print(f"{'would change' if args.dry_run else 'changed'}: {path}")
        for note in notes:
            print(f"    note: {note}")
        if not args.dry_run:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new_text)
    print(f"{changed} file(s) {'would be ' if args.dry_run else ''}changed.")


if __name__ == "__main__":
    main()
