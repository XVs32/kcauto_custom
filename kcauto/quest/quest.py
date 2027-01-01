from kca_enums.expeditions import ExpeditionEnum
from kca_enums.quest_category import QuestCategoryEnum
from util.template_file import load_user_json
from kca_enums.maps import MapEnum
from kca_enums.quest_type import QuestTypeEnum
from kca_enums.quest_state import QuestStateEnum
from kca_enums.quest_progress_flag import QuestProgressFlagEnum
from kca_enums.sorite_rank import SortieRankEnum


def add_unlisted_quests(listed: list[str], catalog, category: str) -> list[str]:
    """Add the quests of a category that the priority list does not mention.

    Time-limited quests go behind the time-limited quests at the start of the list, the others
    go to the end.

    Args:
        listed (list[str]): quest names of a priority file, most important first.
        catalog (Iterable[str]): all quest names of quests.json.
        category (str): "B" (sortie), "C" (PvP) or "D" (expedition).
    """
    unlisted = [
        name
        for name in catalog
        if name not in listed and name.lstrip("0123456789").startswith(category)
    ]
    time_limited = [name for name in unlisted if name[0].isdigit()]
    others = [name for name in unlisted if not name[0].isdigit()]
    start = 0
    while start < len(listed) and listed[start][0].isdigit():
        start += 1
    return listed[:start] + time_limited + listed[start:] + others


class Quest(object):
    name: str | None = None
    quest_id: int | None = None

    category: "QuestCategoryEnum | None" = None
    progress_flag: QuestProgressFlagEnum = QuestProgressFlagEnum.NONE
    next_intervals = None

    completed_count = {}

    static_data = {}

    def __init__(self, name=None, quest_id=None, api_data=None):

        Quest.load_static_data()

        if api_data is not None:
            quest_id = api_data.get("api_no", None)
            self.category = QuestCategoryEnum(api_data.get("api_category", None))
            self.quest_type = QuestTypeEnum(api_data.get("api_type", ""))
            self.state = QuestStateEnum(api_data.get("api_state", 0))
            self.progress_flag = QuestProgressFlagEnum(
                api_data.get("api_progress_flag", 0)
            )
            self.title = api_data.get("api_title", "")
            self.select_rewards = api_data.get("api_select_rewards", None)

        if name != None:
            self.name = name
            self.quest_id = self._get_quest_id(name)
        elif quest_id != None:
            self.quest_id = quest_id
            self.name = self._get_name(quest_id)

        if api_data is None:
            self.progress_flag = QuestProgressFlagEnum.NONE
            self.category = self._get_category_from_static_data()
            self.quest_type = self._get_type_from_static_data()

    @classmethod
    def load_static_data(cls):
        if Quest.static_data == {}:
            Quest.static_data = load_user_json("data|quests|quests.json")
        return Quest.static_data

    @property
    def intervals(self):
        return tuple(Quest.static_data[self.name].get("intervals", (0, 0, 0)))

    @property
    def enemy_context(self):
        return tuple(Quest.static_data[self.name].get("enemy_context", ()))

    @property
    def map_context(self) -> tuple[MapEnum, ...]:
        return tuple(
            MapEnum(m.get("name", ""))
            for m in Quest.static_data[self.name].get("map_context", [])
        )

    @property
    def rank_requirement(self):
        ret = {}
        for map in Quest.static_data[self.name].get("map_context", []):
            ret[MapEnum(map.get("name", ""))] = SortieRankEnum[map.get("min_rank", "E")]

        return ret

    @property
    def exp_context(self):
        return tuple(
            ExpeditionEnum(e)
            for e in Quest.static_data[self.name].get("expedition_context", [])
        )

    @property
    def recommended_map(self):
        ret = []
        for map in Quest.static_data[self.name].get("recommended_map", []):
            ret.append(MapEnum(map))
        return tuple(ret)

    @property
    def fleet_composition(self):
        return Quest.static_data[self.name].get("fleet_composition", {})

    def _get_quest_id(self, name):
        quest = Quest.static_data.get(name, None)
        if quest != None:
            return quest["id"]
        return None

    def _get_name(self, quest_id):
        names = [
            name for name, data in Quest.static_data.items() if data["id"] == quest_id
        ]
        # The game reuses the ids of finished time-limited quests, and a user's quests.json may
        # still have the old quest: take the newest one
        return max(
            names,
            key=lambda name: int(name[:4]) if name[:4].isdigit() else 0,
            default=None,
        )

    def is_kcauto_support_quest(self):
        """Check if the quest is a KC-Auto supported quest."""
        if self.name is None or self.quest_id is None:
            return False
        return True

    def _get_category_from_static_data(self):
        """Get the quest category from static data."""

        name = self.name
        if self.name[0:4].isdigit() == True:
            name = self.name[4:]

        if name[0] == "B":
            return QuestCategoryEnum.SORTIE
        elif name[0] == "C":
            return QuestCategoryEnum.PVP
        elif name[0] == "D":
            return QuestCategoryEnum.EXPEDITION
        elif name[0] == "E":
            return QuestCategoryEnum.REPAIR
        elif name[0] == "F":
            return QuestCategoryEnum.FACTORY

    def _get_type_from_static_data(self):
        """Get the quest type from static data."""
        if self.name in Quest.static_data:
            if Quest.static_data[self.name].get("type", None) == "daily":
                return QuestTypeEnum.DAILY
            elif Quest.static_data[self.name].get("type", None) == "weekly":
                return QuestTypeEnum.WEEKLY
            elif Quest.static_data[self.name].get("type", None) == "monthly":
                return QuestTypeEnum.MONTHLY
            elif Quest.static_data[self.name].get("type", None) == "single":
                return QuestTypeEnum.SINGLE
            elif Quest.static_data[self.name].get("type", None) == "other":
                return QuestTypeEnum.OTHER
        else:
            return None

    def is_factroy_development_quest(self):
        if self.name == "Fd1" or self.name == "Fd3":
            return True
        return False

    def is_factroy_construction_quest(self):
        if self.name == "Fd2" or self.name == "Fd4":
            return True
        return False

    def __repr__(self):
        return f"{self.name} (#{self.quest_id})"
