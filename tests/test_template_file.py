import json
import tempfile
import unittest
from pathlib import Path

from cui.editor import model
from util.template_file import (
    ensure_user_file,
    load_user_json,
    merge,
    user_file_exists,
)

ROOT = Path(__file__).resolve().parents[1]
NAME = "data/quests/quests.json"


class TemplateFileTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_missing_file_is_copied(self):
        template = self.write("template/" + NAME, {"Bd1": {"id": 201}})
        self.assertEqual(load_user_json(NAME, self.root), {"Bd1": {"id": 201}})
        self.assertEqual((self.root / NAME).read_bytes(), template.read_bytes())

    def test_user_wins_and_missing_keys_come_from_template(self):
        self.write("template/" + NAME, {"a": {"map": ["1-1"], "id": 1}, "b": 2})
        user = self.write(NAME, {"a": {"map": ["5-3"]}, "mine": None})
        before = user.read_bytes()
        self.assertEqual(
            load_user_json("data|quests|quests.json", self.root),
            {"a": {"map": ["5-3"], "id": 1}, "mine": None, "b": 2},
        )
        self.assertEqual(user.read_bytes(), before)

    def test_null_and_empty_user_values_are_kept(self):
        self.assertEqual(merge({"a": None, "b": []}, {"a": 1, "b": [1]})["a"], None)
        self.assertEqual(merge({"b": []}, {"b": [1]}), {"b": []})

    def test_existing_file_is_not_overwritten(self):
        self.write("template/" + NAME, {"a": 1})
        user = self.write(NAME, {"a": 2})
        self.assertEqual(ensure_user_file(NAME, self.root), user)
        self.assertEqual(json.loads(user.read_text()), {"a": 2})

    def test_file_without_template(self):
        self.write(NAME, {"a": 1})
        self.assertEqual(load_user_json(NAME, self.root), {"a": 1})

    def test_no_file_at_all(self):
        self.assertFalse(user_file_exists(NAME, self.root))
        with self.assertRaises(FileNotFoundError):
            load_user_json(NAME, self.root)

    def test_cui_lists_new_template_entries(self):
        self.write("template/" + NAME, {"Bd1": {"id": 201}, "Bd2": {"id": 216}})
        self.write(NAME, {"Bd1": {"id": 201}})
        ids = [q.id for q in model.load_quest_catalog(self.root)]
        self.assertEqual(ids, ["Bd1", "Bd2"])


class ShippedTemplateTest(unittest.TestCase):
    def test_every_template_is_valid_json(self):
        for path in (ROOT / "template").rglob("*.json"):
            with self.subTest(path=path.name):
                json.loads(path.read_text(encoding="utf-8"))

    def test_daily_sortie_quests_use_1_1(self):
        path = ROOT / "template" / NAME
        quests = json.loads(path.read_text(encoding="utf-8"))
        for name in ("Bd1", "Bd2", "Bd3"):
            self.assertEqual(quests[name]["recommended_map"], ["B-1-1"])


if __name__ == "__main__":
    unittest.main()
