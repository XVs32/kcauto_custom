#!/usr/bin/env python3
"""Add, update or remove quests in `template/data/quests/quests.json`, using the KC3 quest texts.

The maps of the quests are added to or removed from `data/combat/map_enum.json` as well.

Run `tool/quest/update_kc3_quests_en.py` first to get the latest texts.

Usage:
    python3 tool/quest/add_quest.py 2701B1 2701C1     # these quests
    python3 tool/quest/add_quest.py 2701              # every sortie/PvP/expedition quest of 2701
    python3 tool/quest/add_quest.py --remove 2611     # remove them again

Always compare the printed KC3 text with the printed entry. The fleet is not read from the text:
add `fleet_composition` by hand if you want it. It is kept when the quest is updated.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "kcauto"))

from kca_enums.expeditions import ExpeditionEnum  # noqa: E402

KC3_FILE = ROOT / "data/quests/kc3_quests_en.json"
QUEST_FILE = ROOT / "template/data/quests/quests.json"
MAP_ENUM_FILE = ROOT / "data/combat/map_enum.json"
MAP_DIR = ROOT / "data/combat"

# Goal nodes that are not marked as boss in data/combat/<map>.json
GOAL_NODES = {"1-6": ["N"], "7-1": ["K"]}

TIMES = ["once", "twice", "three", "four", "five", "six", "seven", "eight", "nine"]
# "A1" -> 100, "5" -> 5
EXPEDITIONS = {
    name.split("_", 1)[1]: member.value
    for name, member in ExpeditionEnum.__members__.items()
    if "_" in name
}


def read_times(text):
    """'each boss node twice' -> 2, 'three times' -> 3, '5 times' -> 5, otherwise None."""
    match = re.search(rf"\b(once|twice|(\d+|{'|'.join(TIMES[2:])}) times)\b", text)
    if not match:
        return None
    word = match[2] or match[1]
    return int(word) if word.isdigit() else TIMES.index(word) + 1


def read_maps(desc):
    """{map: needed sorties}, in the order of the text."""

    def find(text):
        maps = re.findall(r"\[W(\d-\d(?:-[A-Z]\d?)?)\]", text)
        # 1-6 has no boss: its goal is node N
        return ["1-6-N" if m == "1-6" else m for m in maps]

    counts = dict.fromkeys(find(desc), 1)
    for part in re.split(r"\. |, (?=[A-Z]-Rank)", desc):
        times = read_times(part)
        if times:
            counts.update(dict.fromkeys(find(part) or counts, times))
    return counts


def with_boss_node(name):
    """'2-4' -> ['2-4-P'], '7-2' -> ['7-2-G', '7-2-M']; a map with a node is kept."""
    if name.count("-") > 1:
        return [name]
    nodes = GOAL_NODES.get(name)
    if nodes is None:
        data = json.loads((MAP_DIR / f"{name}.json").read_text(encoding="utf-8"))
        nodes = [n for n, v in data["nodes"].items() if "boss" in v.get("types", [])]
    return [f"{name}-{node}" for node in nodes] or [name]


def read_expeditions(desc):
    """(expedition ids, needed expeditions)"""
    ids, total = [], 0
    for part in re.split(r"Expeditions? ", desc)[1:]:
        part = part.split(". ")[0]
        found = [
            EXPEDITIONS[name.lstrip("0")]
            for name in re.findall(r"\b([A-Z]\d|\d+)\b(?! times)", part)
        ]
        ids += found
        total += len(found) * (read_times(part) or 1)
    return ids, total


def build_entry(quest_id, text):
    """Make the quests.json entry of a KC3 quest, or None when its text is not understood."""
    code, desc = text["code"], text["desc"]
    period = text["name"].split(" ")[0].lower()
    entry = {
        "id": int(quest_id),
        "type": period if period in ("daily", "weekly", "monthly") else "other",
    }
    category = code.lstrip("0123456789")[0]
    if category == "B":
        maps = read_maps(desc)
        if not maps:
            return None
        entry["recommended_map"] = [f"{code}-{m}" for m in maps for _ in range(maps[m])]
        entry["map_context"] = [
            {"name": f"B-{node}"} for m in maps for node in with_boss_node(m)
        ]
        entry["intervals"] = [sum(maps.values()), 0, 0]
    elif category == "C":
        wins = re.search(r"secure (\d+)", desc, re.IGNORECASE)
        if not wins:
            return None
        entry["intervals"] = [0, int(wins[1]), 0]
    elif category == "D":
        ids, total = read_expeditions(desc)
        if not ids:
            return None
        entry["expedition_context"] = ids
        entry["intervals"] = [0, 0, total]
    else:
        return None
    return entry


def select(codes, names):
    """Names that equal one of the codes, or belong to a year-month such as 2701."""
    return [n for n in names if n in codes or (n[:4].isdigit() and n[:4] in codes)]


def add_quests(quests, kc3, codes):
    """Add the selected KC3 quests to `quests` and return their names."""
    texts = {text["code"]: (quest_id, text) for quest_id, text in kc3.items()}
    added = []
    for code in select(codes, texts):
        quest_id, text = texts[code]
        entry = build_entry(quest_id, text)
        print(f"\n{code} (#{quest_id}) {text['name']}\n  KC3: {text['desc']}")
        if entry is None:
            print("  SKIPPED: no map, PvP or expedition goal found in the text")
            continue
        # The game reuses the ids of finished time-limited quests
        for old in [n for n in quests if quests[n]["id"] == entry["id"] and n != code]:
            print(f"  replaces {old}, which had the same id")
            del quests[old]
        quests[code] = {**quests.get(code, {}), **entry}
        print(f"  new: {json.dumps(quests[code])}")
        added.append(code)
    return added


def update_map_enum(map_enum, quests, changed):
    """Make the quest maps in `map_enum` match the changed quests; an id reuse drops a quest too."""
    for key, value in list(map_enum.items()):
        if value.split("-")[0] in changed:
            del map_enum[key]
    for code in changed:
        for value in quests.get(code, {}).get("recommended_map", []):
            quest, name = value.split("-", 1)
            if quest[0].isdigit():
                map_enum[f"W{name}-{quest}"] = value
            elif quest != "B":
                map_enum[f"W{name.replace('-', '_')}_{quest}"] = value


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("codes", nargs="+", help="quest (2701B1) or year-month (2701)")
    parser.add_argument("--remove", action="store_true", help="remove the quests")
    args = parser.parse_args()

    quests = json.loads(QUEST_FILE.read_text(encoding="utf-8"))
    before = set(quests)
    if args.remove:
        changed = select(args.codes, quests)
        for name in changed:
            del quests[name]
    else:
        kc3 = json.loads(KC3_FILE.read_text(encoding="utf-8"))
        changed = add_quests(quests, kc3, args.codes)

    if not changed:
        sys.exit("Nothing changed: no usable quest found for " + " ".join(args.codes))
    map_enum = json.loads(MAP_ENUM_FILE.read_text(encoding="utf-8"))
    replaced = before - set(quests) - set(changed)
    update_map_enum(map_enum, quests, [*changed, *replaced])
    write_json(QUEST_FILE, quests)
    write_json(MAP_ENUM_FILE, map_enum)
    print(f"\n{'Removed' if args.remove else 'Added'}: {' '.join(changed)}")


if __name__ == "__main__":
    main()
