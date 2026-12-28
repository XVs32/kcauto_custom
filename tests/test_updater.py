"""The self-updater on small fake installations."""

import hashlib
import json
import os
import tarfile
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

import make_manifest
from cui import updater

FOLDER, LAUNCHER = updater.program_paths()
OLD_FILES = {
    "assets/a.png": "a1",
    "assets/edited.png": "e1",
    "assets/gone.png": "g1",
    "configs/noro6/noro6": "fleet1",
    "data/config/combat/B-4-5.json": "c1",
    "data/config/combat/default.json": "d1",
    "data/config/combat/B-E-1.json": "event",
    "data/config/combat/B-E-2.json": "event",
    "data/config/combat/deleted.json": "x1",
    "data/quests/quests.json": "q1",
    "template/same.json": "same",
}
NEW_FILES = {
    "assets/a.png": "a2",
    "assets/edited.png": "e2",
    "assets/gone.png": "g2",
    "assets/new.png": "n2",
    "configs/noro6/noro6": "fleet2",
    "data/config/combat/B-4-5.json": "c2",
    "data/config/combat/default.json": "d1",
    "data/config/combat/deleted.json": "x2",
    "data/quests/quests.json": "q2",
    "template/same.json": "same",
}


def build(folder: Path, version: str, files: dict[str, str]) -> None:
    programs = {
        f"{FOLDER}/run": f"bot {version}",
        f"{FOLDER}/{version}.so": "lib",
        LAUNCHER: f"cui {version}",
    }
    for rel, text in {**files, **programs}.items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    data = {"version": version, "files": make_manifest.collect(folder)}
    (folder / updater.MANIFEST).write_text(json.dumps(data))


def snapshot(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): p.read_text()
        for p in root.rglob("*")
        if p.is_file()
        and p.relative_to(root).parts[0] not in (updater.WORK_DIR, updater.BACKUP_DIR)
    }


class Crash(BaseException):
    """The process dies: no clean-up code may run."""


class Installation(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "install"
        build(self.root, "1.0.0", OLD_FILES)
        # what the user did
        for rel, text in {
            "assets/edited.png": "mine",
            "configs/noro6/noro6": "my fleets",
            "data/config/combat/default.json": "my default",
            "data/config/combat/B-E-2.json": "my event",
            "data/quests/quests.json": "my quests",
            "configs/config_cui.json": "my config",
            "data/temp/api.json": "cache",
        }.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text)
        (self.root / "assets/gone.png").unlink()
        (self.root / "data/config/combat/deleted.json").unlink()
        self.before = snapshot(self.root)

    def prepare(self) -> tuple[Path, updater.Plan]:
        new = updater.begin(self.root) / "new" / "kcauto_custom"
        build(new, "2.0.0", NEW_FILES)
        return new, updater.make_plan(self.root, new)

    def check_updated(self) -> None:
        now = snapshot(self.root)
        self.assertEqual(now.pop(updater.MANIFEST)[:20], '{"version": "2.0.0",')
        self.assertEqual(
            now,
            {
                "assets/a.png": "a2",
                "assets/edited.png": "e2",
                "assets/gone.png": "g2",
                "assets/new.png": "n2",
                "configs/noro6/noro6": "my fleets",
                "configs/noro6/noro6.new": "fleet2",
                "data/config/combat/B-4-5.json": "c2",
                "data/config/combat/default.json": "my default",
                "data/config/combat/B-E-2.json": "my event",
                "data/quests/quests.json": "q2",
                "template/same.json": "same",
                "configs/config_cui.json": "my config",
                "data/temp/api.json": "cache",
                f"{FOLDER}/run": "bot 2.0.0",
                f"{FOLDER}/2.0.0.so": "lib",
                LAUNCHER: "cui 2.0.0",
            },
        )


class InstallTest(Installation):
    def test_file_rules(self) -> None:
        new, plan = self.prepare()
        updater.install(self.root, new, plan)
        self.check_updated()
        self.assertEqual(plan.kept, ["configs/noro6/noro6"])
        backup = self.root / updater.BACKUP_DIR / "1.0.0"
        self.assertEqual((backup / "assets/edited.png").read_text(), "mine")
        self.assertEqual((backup / "data/quests/quests.json").read_text(), "my quests")

        self.assertFalse(updater.recover(self.root))
        with mock.patch.object(updater, "_lock_owner", return_value=None):
            info = updater.finish(self.root)
        self.assertEqual(info["new_version"], "2.0.0")
        self.assertIn("  configs/noro6/noro6", updater.result_lines(info))
        self.assertFalse((self.root / updater.WORK_DIR).exists())
        self.check_updated()

    def test_without_an_old_manifest_everything_that_differs_is_edited(self) -> None:
        (self.root / updater.MANIFEST).unlink()
        _, plan = self.prepare()
        self.assertIn("data/config/combat/B-4-5.json", plan.kept)
        self.assertIn("assets/a.png", plan.backed_up)
        self.assertEqual([m for m in plan.moves if m["src"] is None], [])

    def test_failure_at_every_move_restores_the_old_version(self) -> None:
        real, step, failed = updater._move, 0, True
        while failed:
            calls, failed = 0, False

            def move(src, dst):
                nonlocal calls, failed
                calls += 1
                if calls == step + 1 and not failed:
                    failed = True
                    raise PermissionError("in use")
                real(src, dst)

            new, plan = self.prepare()
            with mock.patch.object(updater, "_move", move):
                if step < 100:
                    try:
                        updater.install(self.root, new, plan)
                    except updater.UpdateError as exc:
                        self.assertIn("old version is back", str(exc))
            if failed:
                self.assertEqual(snapshot(self.root), self.before, f"step {step}")
                step += 1
        self.assertGreater(step, 15)
        self.check_updated()

    def test_crash_at_every_move_is_rolled_back_at_the_next_start(self) -> None:
        real, step, crashed = updater._move, 0, True
        while crashed:
            calls, crashed = 0, False

            def move(src, dst):
                nonlocal calls, crashed
                if calls == step:
                    crashed = True
                    raise Crash
                calls += 1
                real(src, dst)

            new, plan = self.prepare()
            with (
                mock.patch.object(updater, "_move", move),
                mock.patch.object(updater, "_roll_back", side_effect=Crash),
            ):
                try:
                    updater.install(self.root, new, plan)
                except Crash:
                    pass
            if crashed:
                self.assertTrue(updater.recover(self.root))
                self.assertEqual(snapshot(self.root), self.before, f"step {step}")
                step += 1
        self.assertGreater(step, 15)
        self.assertFalse(updater.recover(self.root))
        self.check_updated()

    def test_another_process_owns_the_folder(self) -> None:
        import psutil

        work = updater.begin(self.root)
        parent = psutil.Process(os.getppid())
        (work / "lock").write_text(json.dumps([parent.pid, parent.create_time()]))
        for action in (updater.begin, updater.recover):
            with self.assertRaises(updater.UpdateBusy):
                action(self.root)
        updater.discard(self.root)
        self.assertIsNone(updater.finish(self.root))
        self.assertTrue(work.exists())

    def test_finish_leaves_a_new_download_alone(self) -> None:
        work = updater.begin(self.root)
        self.assertIsNone(updater.finish(self.root))
        self.assertTrue(work.exists())

    def test_bad_manifest_paths(self) -> None:
        for rel in ("../x", "/etc/x", "C:/x", "a\\..\\x"):
            data = {"version": "2.0.0", "files": {rel: ""}}
            (self.root / updater.MANIFEST).write_text(json.dumps(data))
            with self.assertRaises(updater.UpdateError):
                updater.read_manifest(self.root)

    def test_unpack(self) -> None:
        source = self.base / "kcauto_custom"
        build(source, "2.0.0", NEW_FILES)
        os.chmod(source / LAUNCHER, 0o755)
        tar, zipped = self.base / "r.tar.gz", self.base / "r.zip"
        with tarfile.open(tar, "w:gz") as fh:
            fh.add(source, source.name)
        with zipfile.ZipFile(zipped, "w") as fh:
            for path in source.rglob("*"):
                fh.write(path, path.relative_to(self.base))
        for archive in (tar, zipped):
            updater.begin(self.root)
            new = updater.unpack(archive, self.root)
            self.assertEqual(snapshot(new), snapshot(source))
        updater.begin(self.root)
        self.assertTrue(os.access(updater.unpack(tar, self.root) / LAUNCHER, os.X_OK))
        bad = self.base / "bad.tar.gz"
        bad.write_bytes(tar.read_bytes()[:200])
        updater.begin(self.root)
        with self.assertRaises(updater.UpdateError):
            updater.unpack(bad, self.root)


class ReleaseTest(unittest.TestCase):
    DATA = {
        "tag_name": "v4.2.0",
        "assets": [
            {
                "name": "kcauto_custom_linux.tar.gz",
                "size": 5,
                "digest": "sha256:" + "0" * 64,
                "browser_download_url": updater.DOWNLOAD_PREFIX + "v4.2.0/x.tar.gz",
            }
        ],
    }

    def parse(self, current: str, **changes):
        asset = {**self.DATA["assets"][0], **changes}
        data = {**self.DATA, "assets": [asset]}
        return updater.parse_release(data, current, "kcauto_custom_linux.tar.gz")

    def test_versions(self) -> None:
        self.assertEqual(self.parse("4.1.0-beta").version, "4.2.0")
        self.assertEqual(self.parse("4.1.12").version, "4.2.0")
        for current in ("4.2.0-beta", "4.2.0", "4.10.0"):
            self.assertIsNone(self.parse(current))

    def test_unusable_releases(self) -> None:
        for change in (
            {"digest": None},
            {"name": "other"},
            {"browser_download_url": "https://example.com/x"},
        ):
            with self.assertRaises(updater.UpdateError):
                self.parse("4.1.0", **change)


class DownloadTest(unittest.TestCase):
    BODY = b"archive" * 100_000

    def setUp(self) -> None:
        body = self.BODY

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except ConnectionError:
                    pass

            def log_message(self, *args) -> None:
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}/x"
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def release(self, **changes) -> updater.Release:
        values = {
            "size": len(self.BODY),
            "sha256": hashlib.sha256(self.BODY).hexdigest(),
            **changes,
        }
        return updater.Release("2.0.0", "x.zip", self.url, **values)

    def test_download(self) -> None:
        seen = []
        path = updater.download(
            self.release(), self.root, lambda done, total: seen.append(done)
        )
        self.assertEqual(path.read_bytes(), self.BODY)
        self.assertEqual(seen[-1], len(self.BODY))

    def test_problems(self) -> None:
        for change in ({"sha256": "0" * 64}, {"size": 10}, {"size": 10**6}):
            with self.assertRaisesRegex(updater.UpdateError, "damaged"):
                updater.download(self.release(**change), self.root)
        with self.assertRaisesRegex(updater.UpdateError, "disk space"):
            updater.download(self.release(size=1 << 60), self.root)
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(updater.UpdateCancelled):
            updater.download(self.release(), self.root, cancel=cancel)


if __name__ == "__main__":
    unittest.main()
