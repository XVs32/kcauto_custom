"""Self-update of the packaged build (no UI code; see "Updates" in README.md).

A release archive carries ``release_manifest.json``: its version and the SHA-256 of every shipped file outside
``bin/`` and the launcher. Comparing the installed manifest with the files on disk tells which ones the user edited.

An update is prepared in ``.update/`` inside the project root and then installed by renaming, so the running
launcher can replace itself (Windows allows renaming a running .exe). Every move is described in
``.update/journal.json`` first; an interrupted install is rolled back at the next start.
"""

from __future__ import annotations

import errno
import fnmatch
import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
import threading
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Optional

import psutil

REPO = "XVs32/kcauto_custom"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
DOWNLOAD_PREFIX = f"https://github.com/{REPO}/releases/download/"
HEADERS = {"User-Agent": "kcauto-custom-updater"}

MANIFEST = "release_manifest.json"
WORK_DIR = ".update"
BACKUP_DIR = "update_backup"
NEW_SUFFIX = ".new"

# Shipped files that users are expected to edit: an edited one is kept and ours is saved as <name>.new.
# Any other shipped file is replaced, with a copy of an edited one in update_backup/.
USER_FILES = (
    "configs/*",
    "data/config/*",
    "data/quests/*_priority.json",
    "data/expedition/expedition_preset.json",
    "data/equipment/ignore_equipment.json",
)

Progress = Callable[[int, int], None]  # (bytes done, bytes in total)


class UpdateError(RuntimeError):
    """The update cannot go on; the message is shown to the user."""


class UpdateCancelled(UpdateError):
    pass


class UpdateBusy(UpdateError):
    """Another kcauto_cui is working on an update of the same folder."""


# ---------------------------------------------------------------------- #
# checking
# ---------------------------------------------------------------------- #
@dataclass(frozen=True)
class Release:
    version: str  # X.Y.Z
    asset: str
    url: str
    size: int
    sha256: str


def is_packaged() -> bool:
    return bool(getattr(sys, "frozen", False))


def current_version() -> str:
    from version import __version__

    return __version__


def version_key(text: str) -> tuple[int, int, int]:
    """X.Y.Z only: version.py says "4.1.0-beta" in the release tagged v4.1.0."""
    match = re.match(r"v?(\d+)\.(\d+)\.(\d+)", text)
    if match is None:
        raise UpdateError(f"Unknown version format: {text!r}")
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def asset_name(platform: str = sys.platform) -> str:
    if platform == "win32":
        return "kcauto_custom_windows.zip"
    if platform.startswith("linux"):
        return "kcauto_custom_linux.tar.gz"
    raise UpdateError(f"There is no release for {platform}")


def parse_release(data: dict[str, Any], current: str, asset: str) -> Optional[Release]:
    """The release described by the GitHub API answer, or None when it is not newer than ``current``."""
    key = version_key(str(data.get("tag_name", "")))
    if key <= version_key(current):
        return None
    version = ".".join(map(str, key))
    for item in data.get("assets", ()):
        if item.get("name") != asset:
            continue
        digest = item.get("digest") or ""
        url = item.get("browser_download_url") or ""
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise UpdateError(f"v{version} has no checksum for {asset}")
        if not url.startswith(DOWNLOAD_PREFIX):
            raise UpdateError(f"Unexpected download address: {url}")
        return Release(version, asset, url, int(item["size"]), digest[7:])
    raise UpdateError(f"v{version} has no {asset} (yet)")


def check(current: Optional[str] = None) -> Optional[Release]:
    """Ask GitHub for a newer release. Drafts and prereleases are never "latest"."""
    import requests

    try:
        answer = requests.get(LATEST_URL, headers=HEADERS, timeout=10)
        answer.raise_for_status()
        data = answer.json()
    except (requests.RequestException, ValueError) as exc:
        raise UpdateError(f"Cannot check for updates: {exc}") from exc
    return parse_release(data, current or current_version(), asset_name())


# ---------------------------------------------------------------------- #
# working folder
# ---------------------------------------------------------------------- #
_folder_mutex = threading.Lock()  # finish() and begin() run in different threads


def _lock_owner(root: Path, *, ours: bool = False) -> Optional[int]:
    """The pid of another live process (ours: or this one) that is updating this folder."""
    try:
        pid, created = json.loads((root / WORK_DIR / "lock").read_text("utf-8"))
        if (ours or pid != os.getpid()) and psutil.Process(
            pid
        ).create_time() == created:
            return pid
    except (OSError, ValueError, TypeError, psutil.Error):
        pass
    return None


def _check_free(root: Path) -> None:
    if _lock_owner(root) is not None:
        raise UpdateBusy("Another kcauto_cui is updating this folder")


def begin(root: Path) -> Path:
    """An empty working folder, owned by this process."""
    with _folder_mutex:
        return _begin(root)


def _begin(root: Path) -> Path:
    _check_free(root)
    work = root / WORK_DIR
    if (work / "journal.json").exists():
        raise UpdateError("The last update is not finished; restart kcauto_cui first")
    try:
        if work.exists():
            shutil.rmtree(work)
        work.mkdir()
        me = [os.getpid(), psutil.Process().create_time()]
        (work / "lock").write_text(json.dumps(me), encoding="utf-8")
    except OSError as exc:
        raise UpdateError(f"Cannot write to {work}: {exc}") from exc
    return work


def discard(root: Path) -> None:
    """Drop a prepared update that was not installed."""
    if _lock_owner(root) is None and not (root / WORK_DIR / "journal.json").exists():
        shutil.rmtree(root / WORK_DIR, ignore_errors=True)


# ---------------------------------------------------------------------- #
# downloading and unpacking
# ---------------------------------------------------------------------- #
def download(
    release: Release,
    root: Path,
    progress: Progress = lambda done, total: None,
    cancel: Optional[threading.Event] = None,
) -> Path:
    """Download the archive into the working folder and verify it."""
    import requests

    work = begin(root)
    # the archive itself plus its content (about twice its size) and some room to spare
    needed = release.size * 7 // 2
    free = shutil.disk_usage(root).free
    if free < needed:
        raise UpdateError(
            f"Not enough disk space: {needed >> 20} MB needed, {free >> 20} MB free"
        )
    path = work / release.asset
    digest = hashlib.sha256()
    done = 0
    try:
        with requests.get(
            release.url, headers=HEADERS, stream=True, timeout=(10, 60)
        ) as answer:
            answer.raise_for_status()
            with open(path, "wb") as fh:
                for chunk in answer.iter_content(1 << 18):
                    if cancel is not None and cancel.is_set():
                        raise UpdateCancelled("Update cancelled")
                    done += len(chunk)
                    if done > release.size:
                        break
                    fh.write(chunk)
                    digest.update(chunk)
                    progress(done, release.size)
    except (requests.RequestException, OSError) as exc:
        raise UpdateError(f"Download failed: {exc}") from exc
    if done != release.size or digest.hexdigest() != release.sha256:
        raise UpdateError("The download is damaged (wrong checksum); try again")
    return path


def unpack(archive: Path, root: Path) -> Path:
    """Unpack into the working folder and return the folder holding the new release."""
    target = root / WORK_DIR / "new"
    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(target)
        else:
            with tarfile.open(archive) as tarred:
                tarred.extractall(target, filter="data")
    except (OSError, tarfile.TarError, zipfile.BadZipFile, EOFError) as exc:
        raise UpdateError(f"Cannot unpack {archive.name}: {exc}") from exc
    found = [p.parent for p in target.glob(f"*/{MANIFEST}")]
    if len(found) != 1:
        raise UpdateError(f"{archive.name} is not a release that supports updating")
    for rel in program_paths():
        if not (found[0] / rel).exists():
            raise UpdateError(f"{archive.name} has no {rel} (wrong system?)")
    return found[0]


# ---------------------------------------------------------------------- #
# planning
# ---------------------------------------------------------------------- #
def program_paths(platform: str = sys.platform) -> tuple[str, str]:
    """(folder of the bot, launcher)."""
    return (
        "bin/kcauto_custom",
        "kcauto_cui.exe" if platform == "win32" else "kcauto_cui",
    )


def file_hash(path: Path) -> str:
    with open(path, "rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def read_manifest(folder: Path) -> tuple[str, dict[str, str]]:
    """(version, {path: SHA-256})."""
    try:
        data = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
        version, files = str(data["version"]), dict(data["files"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise UpdateError(f"Cannot read {folder / MANIFEST}: {exc}") from exc
    for rel in files:
        path = PurePosixPath(rel)
        if path.is_absolute() or ".." in path.parts or re.search(r"[\\:]", rel):
            raise UpdateError(f"Bad path in {MANIFEST}: {rel!r}")
    return version, files


def is_user_file(rel: str) -> bool:
    return any(fnmatch.fnmatchcase(rel, pattern) for pattern in USER_FILES)


@dataclass
class Plan:
    old_version: str
    new_version: str
    # In this order: {"dst": path, "src": path in the new release or None (remove), "had": dst exists now}
    moves: list[dict[str, Any]] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)  # edited: ours is saved as .new
    backed_up: list[str] = field(default_factory=list)  # edited: replaced


def make_plan(root: Path, new: Path) -> Plan:
    new_version, new_files = read_manifest(new)
    try:
        old_version, old_files = read_manifest(root)
    except UpdateError:  # unknown state: every file that differs counts as edited
        old_version, old_files = "unknown", {}
    plan = Plan(old_version, new_version)

    def move(dst: str, src: Optional[str]) -> None:
        plan.moves.append({"dst": dst, "src": src, "had": os.path.lexists(root / dst)})

    for rel, new_hash in sorted(new_files.items()):
        if not (new / rel).is_file():
            raise UpdateError(f"The new release is incomplete: {rel} is missing")
        path, old_hash = root / rel, old_files.get(rel)
        if not os.path.lexists(path):
            if old_hash is None or not is_user_file(rel):
                move(rel, rel)
            continue  # else: the user deleted it
        disk_hash = file_hash(path) if path.is_file() else ""
        if disk_hash == new_hash:
            continue
        if disk_hash == old_hash:
            move(rel, rel)
        elif old_hash == new_hash:
            continue  # edited, and we have nothing new for it
        elif is_user_file(rel):
            move(rel + NEW_SUFFIX, rel)
            plan.kept.append(rel)
        else:
            move(rel, rel)
            plan.backed_up.append(rel)
    for rel, old_hash in sorted(old_files.items()):
        path = root / rel
        if rel not in new_files and path.is_file() and file_hash(path) == old_hash:
            move(rel, None)
    # The launcher goes last: until then the old one is in place and can roll everything back
    folder, launcher = program_paths()
    for rel in (folder, MANIFEST, launcher):
        move(rel, rel)
    return plan


# ---------------------------------------------------------------------- #
# installing
# ---------------------------------------------------------------------- #
def _move(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(6):
        try:
            os.replace(src, dst)
            return
        except PermissionError:  # Windows: a virus scanner may hold a new file briefly
            if sys.platform != "win32" or attempt == 5:
                raise
            time.sleep(0.5)
        except OSError as exc:
            if exc.errno != errno.EXDEV or not src.is_file():
                raise
            # e.g. configs/ is a link to another disk; dst must never be a partial copy
            temp = dst.with_name(dst.name + ".tmp")
            shutil.copy2(src, temp)
            os.replace(temp, dst)
            src.unlink()
            return


def _write_journal(work: Path, data: dict[str, Any]) -> None:
    temp = work / "journal.tmp"
    with open(temp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(temp, work / "journal.json")


def install(root: Path, new: Path, plan: Plan) -> None:
    """Install the unpacked release; on any error the old files are put back."""
    work = root / WORK_DIR
    try:
        for rel in plan.backed_up:
            copy = root / BACKUP_DIR / plan.old_version / rel
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / rel, copy)
        journal = {
            "new": new.relative_to(work).as_posix(),
            "old_version": plan.old_version,
            "new_version": plan.new_version,
            "moves": plan.moves,
            "kept": plan.kept,
            "backed_up": plan.backed_up,
        }
        _write_journal(work, journal)
    except OSError as exc:
        raise UpdateError(f"Nothing was changed: {exc}") from exc
    try:
        for item in plan.moves:
            if item["had"]:
                _move(root / item["dst"], work / "old" / item["dst"])
            if item["src"] is not None:
                _move(new / item["src"], root / item["dst"])
    except BaseException as exc:
        try:
            _roll_back(root, journal)
        except OSError as again:
            raise UpdateError(
                f"Update failed ({exc}) and the old files could not be put back ({again}). "
                "Start kcauto_cui to try again."
            ) from exc
        if not isinstance(exc, OSError):
            raise
        raise UpdateError(f"Update failed, the old version is back: {exc}") from exc


def _roll_back(root: Path, journal: dict[str, Any]) -> None:
    """Undo the moves that were made, last one first. Safe to repeat after an interruption."""
    work = root / WORK_DIR
    new = work / journal["new"]
    for item in reversed(journal["moves"]):
        dst, old = root / item["dst"], work / "old" / item["dst"]
        moved_away = os.path.lexists(old)
        src = None if item["src"] is None else new / item["src"]
        if src is not None and (moved_away or not item["had"]):
            if os.path.lexists(dst) and not os.path.lexists(src):
                _move(dst, src)
        if moved_away:
            _move(old, dst)
    (work / "journal.json").unlink()


def _is_complete(root: Path, journal: dict[str, Any]) -> bool:
    """The launcher is moved last, so the install is complete once the new one has left the working folder."""
    last = journal["moves"][-1]
    new = root / WORK_DIR / journal["new"] / last["src"]
    return not os.path.lexists(new) and os.path.lexists(root / last["dst"])


def _read_journal(root: Path) -> Optional[dict[str, Any]]:
    try:
        return json.loads((root / WORK_DIR / "journal.json").read_text("utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise UpdateError(f"Cannot read the update journal: {exc}") from exc


def recover(root: Path) -> bool:
    """At start-up: roll back an interrupted install. True when that was necessary."""
    _check_free(root)
    journal = _read_journal(root)
    if journal is None or _is_complete(root, journal):
        return False
    try:
        _roll_back(root, journal)
    except OSError as exc:
        raise UpdateError(f"Cannot undo the interrupted update: {exc}") from exc
    return True


def finish(root: Path) -> Optional[dict[str, Any]]:
    """The UI is running: drop the working folder. Returns the journal of an update that was just installed."""
    with _folder_mutex:
        if (
            not (root / WORK_DIR).exists()
            or _lock_owner(root, ours=True) is not None  # a new download has begun
        ):
            return None
        journal = _read_journal(root)
        # The journal goes first: without it, whatever cannot be deleted now is rubbish for next time
        (root / WORK_DIR / "journal.json").unlink(missing_ok=True)
        shutil.rmtree(root / WORK_DIR, ignore_errors=True)
        return journal


def result_lines(info: dict[str, Any] | Plan) -> list[str]:
    """What happened to the files the user had edited."""
    data = info if isinstance(info, dict) else vars(info)
    lines = []
    if data["kept"]:
        lines.append(
            f"Your edited files were kept; our new versions are next to them as *{NEW_SUFFIX}:"
        )
        lines += [f"  {rel}" for rel in data["kept"]]
    if data["backed_up"]:
        lines.append(
            f"Edited program files were replaced; yours are in {BACKUP_DIR}/{data['old_version']}/:"
        )
        lines += [f"  {rel}" for rel in data["backed_up"]]
    return lines
