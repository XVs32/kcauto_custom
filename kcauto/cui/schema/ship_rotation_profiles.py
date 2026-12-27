"""Ship Rotation profiles, read from the profiles file. Data layer, no UI dependency.

The profiles file is read by load_user_json(): the user's
``configs/ship_rotation_profiles.json`` is created from its template when it does
not exist, and profiles it lacks come from ``template/configs/ship_rotation_profiles.json``.

Only the profile *names* are read here (they are the top-level keys of the file);
the rules themselves are validated by kcauto when it loads the file.

Assumes the process cwd is the kcauto project root (as required by the CUI).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional

from ..i18n import t
from util.template_file import load_user_json

ENABLED_KEY = "ship_rotation.enabled"
PROFILE_KEY = "ship_rotation.profile"
COMBAT_ENABLED_KEY = "combat.enabled"

DEFAULT_PROFILE = "akashi_repair"
RULES_FILE = "configs|ship_rotation_profiles.json"

_cache: dict[tuple[int, int], "ProfileList"] = {}


@dataclass(frozen=True)
class ProfileList:
    names: tuple[str, ...] = ()  # profile names, in file order
    source: Optional[str] = (
        None  # relative path of the file that was read; None = no file found
    )
    error: Optional[str] = None  # the file exists but is unusable


def load() -> ProfileList:
    """Read the available profiles. The result is cached until the file changes."""
    path = Path(*RULES_FILE.split("|"))
    relative = RULES_FILE.replace("|", "/")

    try:
        stat = path.stat()
    except FileNotFoundError:
        stat = None
    except OSError as exc:
        return ProfileList(
            (),
            relative,
            t("cannot read {file}: {error}", file=relative, error=exc),
        )

    if stat is not None:
        stamp = (stat.st_mtime_ns, stat.st_size)
        cached = _cache.get(stamp)
        if cached is not None:
            return cached

    try:
        data = load_user_json(RULES_FILE)
    except FileNotFoundError:
        return ProfileList()
    except (OSError, ValueError) as exc:
        return ProfileList(
            (),
            relative,
            t("cannot read {file}: {error}", file=relative, error=exc),
        )

    result = _parse(data, relative)

    try:
        stat = path.stat()
    except OSError:
        return result

    stamp = (stat.st_mtime_ns, stat.st_size)
    _cache[stamp] = result
    return result


def _parse(data: Any, relative: str) -> ProfileList:
    """Validate the top-level profile structure and extract profile names."""
    if not isinstance(data, dict):
        return ProfileList(
            (),
            relative,
            t("{file}: the top level must be an object of profiles", file=relative),
        )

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

    return ProfileList(tuple(data), relative, error)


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


# Ship rotation and passive repair are always off while combat is enabled (none can be used together with combat).
COMBAT_EXCLUSIVE_KEYS = (ENABLED_KEY, "passive_repair.enabled")


def forced_off(values: Mapping[str, Any]) -> bool:
    """Combat is enabled, so ship rotation and passive repair are forced off."""
    return values.get(COMBAT_ENABLED_KEY) is True


def is_forced_off(values: Mapping[str, Any], key: str) -> bool:
    """Whether this very setting is currently forced off by the enabled combat module."""
    return key in COMBAT_EXCLUSIVE_KEYS and forced_off(values)
