"""Ship Rotation profiles, read from the profiles file. Data layer, no UI dependency.

The profiles file is looked up the way kcauto's ``ship_rotation`` module does it: the user's
``configs/ship_rotation_profiles.json`` first, then ``template/configs/ship_rotation_profiles.json``.
Only the profile *names* are read here (they are the top-level keys of the file); the rules
themselves are validated by kcauto when it loads the file.

The feature used to be called ``ship_switcher`` (and before that it was "Akashi repair on/off"): the legacy key
names are still understood by ``migrate`` so that an old config keeps its settings.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional

from ..i18n import t

ENABLED_KEY = "ship_rotation.enabled"
PROFILE_KEY = "ship_rotation.profile"
COMBAT_ENABLED_KEY = "combat.enabled"

# Old names, read by ``migrate`` only
LEGACY_ENABLED_KEY = "ship_switcher.enabled"
LEGACY_PROFILE_KEY = "ship_switcher.profile"
LEGACY_SLOTS_KEY = "ship_switcher.slots"
_RENAMED = ((LEGACY_ENABLED_KEY, ENABLED_KEY), (LEGACY_PROFILE_KEY, PROFILE_KEY))

DEFAULT_PROFILE = "akashi_repair"

# The user's copy first, then the template (the same order kcauto uses)
RULES_FILES = (
    "configs/ship_rotation_profiles.json",
    "template/configs/ship_rotation_profiles.json",
)

_root: Optional[Path] = None
_cache: dict[Path, tuple[tuple[int, int], "ProfileList"]] = {}


@dataclass(frozen=True)
class ProfileList:
    names: tuple[str, ...] = ()  # profile names, in file order
    source: Optional[str] = None  # relative path of the file that was read; None = no file found
    error: Optional[str] = None  # the file exists but is unusable


def configure(root: Any) -> None:
    """Set the kcauto root directory explicitly (default: found automatically, see ``find_root``)."""
    global _root
    _root = Path(root) if root else None
    _cache.clear()


def find_root() -> Path:
    """The kcauto root: the closest parent directory of this file that has ``template/configs``."""
    if _root is not None:
        return _root
    for parent in Path(__file__).resolve().parents:
        if (parent / "template" / "configs").is_dir():
            return parent
    return Path.cwd()


def load(root: Any = None) -> ProfileList:
    """Read the available profiles. The result is cached until the file changes."""
    base = Path(root) if root is not None else find_root()
    for relative in RULES_FILES:
        path = base / relative
        if path.is_file():
            return _read(path, relative)
    return ProfileList()


def _read(path: Path, relative: str) -> ProfileList:
    try:
        stat = path.stat()
    except OSError:
        return ProfileList()
    stamp = (stat.st_mtime_ns, stat.st_size)
    cached = _cache.get(path)
    if cached is not None and cached[0] == stamp:
        return cached[1]

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        result = ProfileList((), relative, t("cannot read {file}: {error}", file=relative, error=exc))
    else:
        if not isinstance(data, dict):
            result = ProfileList(
                (), relative, t("{file}: the top level must be an object of profiles", file=relative)
            )
        else:
            bad = [k for k, v in data.items() if not isinstance(v, list) or not v]
            error = (
                t(
                    "{file}: profile {name} must be a non-empty list of variants",
                    file=relative,
                    name=bad[0],
                )
                if bad
                else None
            )
            result = ProfileList(tuple(data), relative, error)

    _cache[path] = (stamp, result)
    return result


def profile_names() -> tuple[str, ...]:
    """Choices offered for ``ship_rotation.profile``.

    Never empty, so an ENUM editor cannot divide by zero while the rules file is missing or broken:
    the default profile is offered then, and ``rules.validate_cross`` reports the real problem.
    """
    return load().names or (DEFAULT_PROFILE,)


class LiveChoices(Sequence):
    """A tuple-like view of a list that is recomputed on every access.

    Used as ``Field.choices`` so that the code that already reads ``field.choices`` (iterating, ``in``,
    ``len``, indexing, ``index``) follows the rules file without any change.
    """

    def __init__(self, provider: Callable[[], Any]) -> None:
        self._provider = provider

    def _items(self) -> tuple:
        return tuple(self._provider())

    def __len__(self) -> int:
        return len(self._items())

    def __getitem__(self, index):
        return self._items()[index]

    def __iter__(self):
        return iter(self._items())

    def __contains__(self, value) -> bool:
        return value in self._items()

    def __repr__(self) -> str:
        return f"LiveChoices{self._items()!r}"


PROFILE_CHOICES = LiveChoices(profile_names)


def state(values: Mapping[str, Any]) -> str:
    """ "off" | "on" | "missing" (enabled, but the selected profile is not in the profiles file)."""
    if values.get(ENABLED_KEY) is not True:
        return "off"
    return "on" if values.get(PROFILE_KEY) in load().names else "missing"


def forced_off(values: Mapping[str, Any]) -> bool:
    """Ship rotation is always off while combat is enabled (the two cannot be used together)."""
    return values.get(COMBAT_ENABLED_KEY) is True


def migrate(values: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Upgrade a config written by an older version.

    * ``ship_switcher.enabled`` / ``ship_switcher.profile`` become ``ship_rotation.enabled`` / ``ship_rotation.profile``
      with their values kept (an Akashi-repair user must not find the feature silently switched off). The old key wins
      over the new one: at this point a new key is normally only the default that the template or the schema filled in.
    * The legacy ``ship_switcher.slots`` is removed (its rules cannot be converted; a note is added when it had content).
    * A profile is set when there is none.

    Returns ``(new_values, notes)``; show the notes to the user.
    """
    out = dict(values)
    notes: list[str] = []
    renamed = False
    for old, new in _RENAMED:
        if old in out:
            out[new] = out.pop(old)
            renamed = True
    if renamed:
        notes.append(
            t(
                "ship_switcher.enabled / ship_switcher.profile are now ship_rotation.enabled / ship_rotation.profile; "
                "your settings were kept"
            )
        )
    if out.pop(LEGACY_SLOTS_KEY, None):
        notes.append(
            t("ship_switcher.slots is no longer supported and was removed; choose a profile instead")
        )
    profile = out.get(PROFILE_KEY)
    if not isinstance(profile, str) or not profile:
        out[PROFILE_KEY] = DEFAULT_PROFILE
    return out, notes
