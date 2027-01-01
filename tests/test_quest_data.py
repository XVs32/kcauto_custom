"""Quest data: run with ``python -m unittest discover -s tests -t .`` from the repo root."""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kcauto"), str(ROOT / "tool/quest")]

import add_quest  # noqa: E402
from quest.quest import Quest, add_unlisted_quests  # noqa: E402


def text(code, desc, name="Weekly [Time-limited] Test"):
    return {"code": code, "name": name, "desc": desc}


class PriorityTest(unittest.TestCase):
    def test_unlisted_quests_are_added(self):
        catalog = ["Bd1", "By16", "Cd1", "2701B1", "2701C1", "2612B5"]
        self.assertEqual(
            add_unlisted_quests(["2612B5", "Bd1"], catalog, "B"),
            ["2612B5", "2701B1", "Bd1", "By16"],
        )

    def test_listed_order_is_kept(self):
        listed = ["Bd1", "2701B1", "Bd2"]
        self.assertEqual(add_unlisted_quests(listed, listed, "B"), listed)


class QuestNameTest(unittest.TestCase):
    def test_reused_id_gives_the_newest_quest(self):
        data = {"2508C1": {"id": 381}, "2611C1": {"id": 381}, "Cd1": {"id": 303}}
        with mock.patch.object(Quest, "static_data", data):
            self.assertEqual(Quest(quest_id=381).name, "2611C1")
            self.assertEqual(Quest(quest_id=303).name, "Cd1")


class AddQuestTest(unittest.TestCase):
    def test_sortie(self):
        desc = (
            "Sortie 3 DE to [W1-3], [W7-2-M] and [W1-6]. A-Rank+ each boss node once. "
            "Reach [W1-6-N] three times."
        )
        self.assertEqual(
            add_quest.build_entry("979", text("2604B7", desc)),
            {
                "id": 979,
                "type": "weekly",
                "recommended_map": [
                    "2604B7-1-3",
                    "2604B7-7-2-M",
                    "2604B7-1-6-N",
                    "2604B7-1-6-N",
                    "2604B7-1-6-N",
                ],
                "map_context": [
                    {"name": "B-1-3-J"},
                    {"name": "B-7-2-M"},
                    {"name": "B-1-6-N"},
                ],
                "intervals": [5, 0, 0],
            },
        )

    def test_default_node_is_the_boss_node(self):
        for name, nodes in {
            "2-4": "2-4-P",
            "7-1": "7-1-K",
            "1-6": "1-6-N",
            "5-6": "5-6-Z",
            "7-2": "7-2-M",
            "7-5-Q": "7-5-Q",
        }.items():
            self.assertEqual(add_quest.with_boss_node(name), nodes)

    def test_map_enum_follows_the_quests(self):
        enum = {"W2_4": "B-2-4", "W1-1-2611B1": "2611B1-1-1"}
        quests = {
            "2701B1": {"recommended_map": ["2701B1-1-2", "2701B1-1-2"]},
            "By15": {"recommended_map": ["By15-7-2-M"]},
        }
        add_quest.update_map_enum(enum, quests, ["2701B1", "By15", "2611B1"])
        self.assertEqual(
            enum,
            {
                "W2_4": "B-2-4",
                "W1-2-2701B1": "2701B1-1-2",
                "W7_2_M_By15": "By15-7-2-M",
            },
        )

    def test_remove_keeps_general_maps(self):
        enum = {"W1_1": "B-1-1", "W5_1_By15": "By15-5-1", "W1-1-2611B1": "2611B1-1-1"}
        add_quest.update_map_enum(enum, {}, ["By15", "B", "2611B1"])
        self.assertEqual(enum, {"W1_1": "B-1-1", "W5_1_By15": "By15-5-1"})

    def test_pvp(self):
        desc = "Secure 4 A-Rank+ victories in Exercises using 3 DE."
        entry = add_quest.build_entry("369", text("2611C3", desc))
        self.assertEqual(entry["intervals"], [0, 4, 0])

    def test_expedition(self):
        desc = "Have 2026 Bauxite. Complete Expeditions 03, A1 and A3 once, and Expedition 07 twice."
        entry = add_quest.build_entry("451", text("2604D1", desc, "[Spring] Test"))
        self.assertEqual(entry["type"], "other")
        self.assertEqual(entry["expedition_context"], [3, 100, 102, 7])
        self.assertEqual(entry["intervals"], [0, 0, 5])

    def test_period(self):
        for name, period in {
            "Weekly [Halloween] Test": "weekly",
            "Annual Test - May": "annual",
            "[Hinamatsuri] Weekly EOs": None,
        }.items():
            self.assertEqual(add_quest.read_period(name), period)

    def test_add_replaces_reused_id_and_keeps_fleet(self):
        kc3 = {
            "381": text("2611C1", "Secure 3 victories in Exercises."),
            "866": text("2611B1", "Have 8 Saury in your inventory."),
            "867": text("2611C2", "Secure 3 victories in Exercises.", "[Saury] Test"),
        }
        quests = {"2508C1": {"id": 381}, "2611C1": {"id": 1, "fleet_composition": {}}}
        with redirect_stdout(io.StringIO()):
            self.assertEqual(add_quest.add_quests(quests, kc3, ["2611"]), ["2611C1"])
        self.assertEqual(list(quests), ["2611C1"])
        self.assertEqual(quests["2611C1"]["id"], 381)
        self.assertIn("fleet_composition", quests["2611C1"])


if __name__ == "__main__":
    unittest.main()
