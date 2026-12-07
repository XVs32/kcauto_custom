"""Ship rotation: decides which ships a fleet should hold, from the state of the ships.

It only produces a ``ShipList``; making the fleet match it is fleet_switcher's job.
Profiles are written in ``configs/ship_rotation_profiles.json`` (see README.md).
"""

from typing import Optional

import combat.combat_core as com
import config.config_core as cfg
import fleet.fleet_core as flt
import repair.repair_core as rep
import ships.ships_core as shp
from fleet_switcher.ship_list import ShipList
from ship_rotation import engine
from util.json_data import JsonData
from util.logger import Log

FLEET_ID = 1
MAX_SLOTS = 6

# JsonData paths ('|' separates the folders)
PROFILES_FILE = "configs|ship_rotation_profiles.json"
TEMPLATE_PROFILES_FILE = "template|configs|ship_rotation_profiles.json"


class ShipRotationCore(object):
    _profile = None
    _profile_name = None

    def plan(self) -> Optional[ShipList]:
        """
        The ships the fleet should hold, or None when there is nothing to do: rotation is off,
        the profile cannot be used, no variant applies, a required slot cannot be filled,
        or the fleet is already right. Reads the game state, never touches the GUI.
        """
        rotation_cfg = cfg.config.ship_rotation
        if not rotation_cfg.enabled:
            return None

        profile = self._get_profile(rotation_cfg.profile)
        if profile is None:
            return None

        ctx = self._build_context()
        variant, target = engine.plan(profile, ctx, MAX_SLOTS)

        if target is None:
            Log.log_debug_1(f"Ship Rotation: no applicable plan (variant={variant}).")
            return None
        if not target:
            Log.log_warn("Ship Rotation: plan would empty the fleet; aborted.")
            return None
        if [s.production_id for s in target] == [s.production_id for s in ctx.fleet]:
            return None

        Log.log_msg(f"Need to switch ships (variant: {variant}).")
        return ShipList(FLEET_ID, tuple(target))

    def on_switched(self):
        """Call after the fleet was switched: other ships mean the next sortie may be possible now."""
        com.combat.set_next_sortie_time(override=True)

    # ───────────── internals ─────────────
    def _get_profile(self, name):
        """The selected profile; (re)loaded when the profile name changes. None if it cannot be loaded."""
        if name != self._profile_name:
            self._profile = None
            self._profile_name = name
            try:
                data, created = JsonData.load_or_create(
                    PROFILES_FILE, TEMPLATE_PROFILES_FILE
                )
                if created:
                    Log.log_warn(
                        "ship_rotation_profiles.json not found, created it from the template."
                    )
                self._profile = engine.parse_rules(data).get(name)
                Log.log_msg(f"Ship Rotation profile: {name}")
            except (engine.RuleError, OSError, ValueError) as e:
                Log.log_error(f"Ship Rotation profiles not loaded: {e}")
        return self._profile

    def _build_context(self) -> engine.PlanContext:
        """
        fleet: the ships of the fleet, in slot order
        pool : every ship that can be selected (level descending, the in-game list order): the ships
               of the fleet, plus the ships that are neither in another fleet nor in a repair dock
        """
        fleet_ships = list(flt.fleets.fleets[flt.fleets.ACTIVE_FLEET_KEY][FLEET_ID].ships)
        fleet_ids = {s.production_id for s in fleet_ships}
        other_ids = {s.production_id for s in flt.fleets.ships_in_fleets} - fleet_ids
        repairing = set(rep.repair.ships_under_repair)

        pool = sorted(
            (
                s
                for s in shp.ships.ship_pool.values()
                if s.production_id in fleet_ids
                or (s.production_id not in other_ids and s.production_id not in repairing)
            ),
            key=lambda s: (-s.level, s.sort_id, s.production_id),
        )
        return engine.PlanContext(fleet_ships, pool, len(repairing))


ship_rotation = ShipRotationCore()
