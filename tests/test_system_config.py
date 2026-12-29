"""System config: run with ``python -m unittest discover tests`` from the repo root."""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kcauto"))

import args.args_core as arg  # noqa: E402
from util.logger import Log  # noqa: E402

SYSTEM = Path("configs/system_config.json")
USER = Path("configs/config_cui.json")
TEMPLATE = Path("template/configs/system_config.json")


class SystemConfigTest(unittest.TestCase):
    def setUp(self):
        # Work on a copy, so that the real configs and logs are never touched
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        for name in ("configs", "log", "template/configs", "data/combat"):
            os.makedirs(name)
        for name in ("system_config.json", "config_cui.json"):
            shutil.copy(ROOT / "template/configs" / name, "template/configs")
        shutil.copy("template/configs/config_cui.json", USER)
        shutil.copy(ROOT / "data/combat/map_enum.json", "data/combat")

        arg.args.parsed_args = Namespace(
            cfg="config_cui", cfg_path=None, debug_output=False
        )
        Log.enabled = False
        # These need the whole bot (screen, browser) and import config_core back
        for name in ("combat.lbas_core", "combat.combat_core"):
            sys.modules.setdefault(name, mock.MagicMock())
        with redirect_stdout(io.StringIO()):
            import config.config_core as cfg
        self.cfg = cfg
        patcher = mock.patch.object(cfg, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, path, **changes):
        data = json.loads(path.read_text()) if path.exists() else {}
        data.update({key.replace("__", "."): value for key, value in changes.items()})
        path.write_text(json.dumps(data))
        later = os.path.getmtime(path) + 10
        os.utime(path, (later, later))

    def test_defaults_are_the_old_constants(self):
        system = self.cfg.Config().system
        self.assertEqual(json.loads(SYSTEM.read_text()), system._values)
        self.assertEqual([0.3, 0.7], system["kca.operation_delay"])
        self.assertEqual(180, system["expedition.passive_interval"])

    def test_missing_key_comes_from_template(self):
        SYSTEM.write_text('{"log.keep_days": 7}')
        system = self.cfg.Config().system
        self.assertEqual(7, system["log.keep_days"])
        self.assertEqual(20, system["kca.loop_interval"])

    def test_the_two_files_stay_separate(self):
        user = json.loads(USER.read_text())
        del user["pvp.enabled"]  # makes compatibility_fix write the user config back
        USER.write_text(json.dumps(user))
        self.write(SYSTEM, combat__enabled=True)
        config = self.cfg.Config()
        self.assertFalse(config.combat.enabled)
        written = json.loads(USER.read_text())
        self.assertIn("pvp.enabled", written)
        self.assertFalse(set(json.loads(TEMPLATE.read_text())) & set(written))

    def test_reload_when_either_file_changes(self):
        config = self.cfg.Config()
        self.assertFalse(config.config_changed)
        self.write(SYSTEM, kca__loop_interval=5)
        self.assertTrue(config.config_changed)
        self.assertTrue(config.initialize_config())
        self.assertEqual(5, config.system["kca.loop_interval"])
        self.assertFalse(config.config_changed)
        self.write(USER, pvp__enabled=True)
        self.assertTrue(config.config_changed)
        self.assertTrue(config.initialize_config())
        self.assertTrue(config.pvp.enabled)

    def test_bad_reload_keeps_the_old_config(self):
        config = self.cfg.Config()
        self.write(SYSTEM, kca__loop_interval=-1)
        self.assertFalse(config.initialize_config())
        SYSTEM.write_text("{ not json")
        self.assertFalse(config.initialize_config())
        self.assertEqual(20, config.system["kca.loop_interval"])

    def test_bad_value_stops_startup(self):
        for key, value in (
            ("kca.operation_delay", [0.7, 0.3]),
            ("kca.operation_delay", 0.5),
            ("quest.reset_delay", [1, 60]),
            ("fleet_switcher.retry", 0),
            ("log.keep_days", "30"),
            ("log.keep_days", True),
            ("api.timeout", float("nan")),
        ):
            with self.subTest(key=key, value=value):
                SYSTEM.write_text(json.dumps({key: value}))
                with self.assertRaises(SystemExit):
                    self.cfg.Config()

    def test_remove_old_logs(self):
        now = datetime.now()
        names = [
            (now - timedelta(days=days)).strftime("%Y-%m-%d-%H-%M-%S") + ".log"
            for days in (0, 6, 8)
        ]
        for name in names:
            Path("log", name).touch()
        Log.remove_old_logs(7)
        self.assertEqual(sorted(names[:2]), sorted(os.listdir("log")))


if __name__ == "__main__":
    unittest.main()
