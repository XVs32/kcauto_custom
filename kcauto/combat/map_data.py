from combat.node import MapNode, EmptyNode
from kca_enums.event_difficulties import EventDifficultyEnum
from kca_enums.maps import MapEnum
from util.json_data import JsonData


class MapData(object):
    """One map: static data from data/combat/<map>.json, plus its live progress
    from the mapinfo API."""

    def __init__(self, enum: MapEnum):
        self.enum = enum.world_and_map_enum

        # static data, loaded on first use
        self._loaded = False
        self._page = 1
        self._enemy_context = []
        self._stages = []  # boss node of each stage, in order
        self._nodes = {}  # key(str) , value(MapNode)
        self._edges = {}

        # live data
        self.cleared = False
        self.gauge_num = 1
        self.defeat_count = None
        self.required_defeat_count = None  # None when no gauge is left
        self.lbas_bases = []
        self.difficulty = None

    def _load(self):
        if self._loaded:
            return
        data = JsonData.load_json(f"data|combat|{self.enum.world_and_map}.json")

        self._page = data.get("page", 1)
        self._enemy_context = list(data.get("enemy_context", []))
        self._stages = list(data.get("stages", []))

        for node_name in data["nodes"]:
            self._nodes[node_name] = MapNode(node_name, data["nodes"][node_name])

        for edge in data["edges"]:
            node_a = data["edges"][edge][0]
            node_b = data["edges"][edge][1]
            self._edges[int(edge)] = (
                self._nodes.get(node_a, EmptyNode(node_a)),
                self._nodes.get(node_b, EmptyNode(node_b)),
            )
        self._loaded = True

    @property
    def page(self) -> int:
        self._load()
        return self._page

    @property
    def enemy_context(self) -> list[str]:
        self._load()
        return self._enemy_context

    @property
    def stages(self) -> list[str]:
        self._load()
        return self._stages

    @property
    def nodes(self) -> dict[str, MapNode]:
        self._load()
        return self._nodes

    @property
    def edges(self) -> dict[int, tuple[MapNode, MapNode]]:
        self._load()
        return self._edges

    def is_node_exist(self, node_name: str) -> bool:
        return node_name in self.nodes

    def update_from_api(self, data: dict):
        """Update the live data from this map's entry in api_map_info."""
        self.cleared = data.get("api_cleared", 0) == 1
        self.gauge_num = data.get("api_gauge_num", 1)
        self.defeat_count = data.get("api_defeat_count")
        self.required_defeat_count = data.get("api_required_defeat_count")
        self.lbas_bases = data.get("api_air_base_decks", [])
        if "api_eventmap" in data:
            self.difficulty = EventDifficultyEnum(
                data["api_eventmap"]["api_selected_rank"]
            )

    @property
    def is_multi_stage(self) -> bool:
        return len(self.stages) > 0

    @property
    def current_stage(self) -> int:
        """Current stage of a multi stage map, starts from 1.

        api_gauge_num goes back to 1 once the map is cleared, but the map stays in
        its last stage.
        """
        if self.required_defeat_count is None:
            return len(self.stages)
        return min(self.gauge_num, len(self.stages))

    def resolve_stage(self, target: MapEnum) -> MapEnum:
        """Get the map to sortie to in order to reach target.

        No node in target: the current stage, target's quest is kept.
        Target stage not reached yet: the current stage.
        Otherwise: target itself.
        """
        if not self.is_multi_stage:
            return target

        current_node = self.stages[self.current_stage - 1]
        if target.variant is None:
            return MapEnum(f"{target.value}-{current_node}")
        if (
            target.variant in self.stages
            and self.stages.index(target.variant) >= self.current_stage
        ):
            return MapEnum(f"{self.enum.value}-{current_node}")
        return target
