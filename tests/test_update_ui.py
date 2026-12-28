"""The update dialogs in the real (headless) UI; the network and the installer are replaced."""

import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from cui import updater
from cui.app import KcautoCui, OfferUpdate, UpdateProgress
from cui.runner import Runner
from cui.store import ConfigStore
from cui.widgets.bars import StatusBar

from . import ROOT

RELEASE = updater.Release("99.0.0", "x.zip", "https://example.invalid", 1 << 20, "0")


class UpdateUiTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        shutil.copytree(ROOT / "template" / "configs", "template/configs")
        self.packaged = self.patch("is_packaged", return_value=True)
        self.check = self.patch("check", return_value=RELEASE)

    def patch(self, name: str, **kwargs):
        patcher = mock.patch.object(updater, name, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def app(self, **kwargs) -> KcautoCui:
        store = ConfigStore(
            "configs/config_cui.json", "template/configs/config_cui.json"
        )
        kwargs.setdefault("update_check", True)
        return KcautoCui(store, Runner(cwd=os.getcwd()), **kwargs)

    async def until(self, pilot, condition) -> None:
        end = time.monotonic() + 10
        while not condition():
            self.assertLess(time.monotonic(), end, "timed out")
            await pilot.pause(0.02)

    def prefs(self) -> dict:
        path = Path("configs/cui_prefs.json")
        return json.loads(path.read_text()) if path.exists() else {}

    async def choose(self, *keys: str) -> KcautoCui:
        app = self.app()
        async with app.run_test(size=(120, 40)) as pilot:
            await self.until(pilot, lambda: isinstance(app.screen, OfferUpdate))
            await pilot.press(*keys)
            await self.until(pilot, lambda: len(app.screen_stack) == 1)
            self.assertEqual(app._dash.query_one(StatusBar).update_version, "99.0.0")
        return app

    async def test_enter_alone_installs_nothing(self) -> None:
        await self.choose("enter")
        self.assertEqual(self.prefs(), {})

    async def test_do_not_ask_again(self) -> None:
        await self.choose("down", "down", "enter")
        self.assertEqual(self.prefs(), {"update_check": False})

    async def test_skip_this_version(self) -> None:
        await self.choose("down", "enter")
        self.assertEqual(self.prefs(), {"skip_update": "99.0.0"})
        app = self.app()
        async with app.run_test() as pilot:
            await self.until(pilot, lambda: self.check.call_count == 2)
            await pilot.pause(0.2)
            self.assertEqual(len(app.screen_stack), 1)
            await pilot.press("i")  # asking for it still works
            await self.until(pilot, lambda: isinstance(app.screen, OfferUpdate))

    async def test_no_check(self) -> None:
        app = self.app(update_check=False)
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
        self.check.assert_not_called()

    async def test_source_checkout_is_never_installed(self) -> None:
        self.packaged.return_value = False
        app = self.app()
        async with app.run_test() as pilot:
            status = app._dash.query_one(StatusBar)
            await self.until(pilot, lambda: status.update_version)
            self.assertEqual(len(app.screen_stack), 1)

    async def test_install_leaves_the_app_with_the_new_folder(self) -> None:
        self.patch("download", return_value=Path("x.zip"))
        self.patch("unpack", return_value=Path("new"))
        app = self.app()
        async with app.run_test() as pilot:
            await self.until(pilot, lambda: isinstance(app.screen, OfferUpdate))
            await pilot.press("up", "enter")
            await self.until(pilot, lambda: app.return_value is not None)
        self.assertEqual(app.return_value, Path("new"))

    async def test_cancel_and_failure_return_to_the_dashboard(self) -> None:
        def download(release, root, progress, cancel):
            progress(1, 2)
            self.assertTrue(cancel.wait(10))
            raise updater.UpdateCancelled("Update cancelled")

        self.patch("download", side_effect=download)
        app = self.app()
        async with app.run_test() as pilot:
            await self.until(pilot, lambda: isinstance(app.screen, OfferUpdate))
            await pilot.press("up", "enter")
            await self.until(pilot, lambda: isinstance(app.screen, UpdateProgress))
            await pilot.press("escape")
            await self.until(pilot, lambda: len(app.screen_stack) == 1)
        self.assertIsNone(app.return_value)


if __name__ == "__main__":
    unittest.main()
