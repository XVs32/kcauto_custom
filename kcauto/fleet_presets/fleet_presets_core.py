"""Fleet presets: decides which ships (and equipment) a context needs, from the Noro6 presets and the game's own presets.

It only decides; fleet_switcher carries it out (``plan`` -> ``fleet_switcher.apply`` -> ``on_switched``).
Contexts: "combat", "pvp", "expedition", "factory_develop", "factory_build".
"""

from random import choice
from typing import Optional, Union

import combat.combat_core as com
import config.config_core as cfg
import expedition.expedition_core as exp
import fleet.fleet_core as flt
import fleet_switcher.fleet_switcher_core as fsw
import nav.nav as nav
import pvp.pvp_core as pvp
import ships.ships_core as shp
from constants import AUTO_PRESET
from fleet.fleet import Fleet
from kca_enums.fleet import FleetEnum
from kca_enums.ship_types import ShipTypeEnum
from util.logger import Log


class FleetPlanError(Exception):
    """No fleet can be planned for the context (the reason has been logged)."""


class FleetPresetsCore(object):
    next_combat_preset = None

    def __init__(self):
        self._set_next_combat_preset()

    def plan(self, context) -> Optional[Union[list[Fleet], int]]:
        """
        The fleets to make up (the number of a fleet preset stored in the game, for those), or None when
        fleet switching is disabled for the context. Raises FleetPlanError when nothing can be planned.
        """
        preset_id = self._get_next_preset_id(context)

        if preset_id is None:
            Log.log_debug_1("Fleet switch disabled.")
            return None
        if preset_id != AUTO_PRESET:
            return preset_id

        if context == "combat":
            return self._plan_combat()
        if context == "pvp":
            return self._plan_pvp()
        if context == "expedition":
            return self._plan_expedition()
        if context == "factory_develop":
            return self._plan_secretary(cfg.config.factory.develop_secretary, "develop")
        if context == "factory_build":
            return self._plan_secretary(cfg.config.factory.build_secretary, "construction")
        return None

    def on_switched(self, context, target):
        """Call after ``target`` was carried out."""
        if isinstance(target, int):  # a preset of the game
            if context == "combat":
                self._set_next_combat_preset()
        elif context == "combat":
            nav.navigate.to("refresh_home")  # the combined fleet flag comes from the refreshed game data
            fsw.fleet_switcher.set_combined_mode(cfg.config.combat.fleet_mode)
            # Check if next combat possible, since new ship is switched in
            com.combat.set_next_sortie_time(override=True)

    # ───────────── the contexts ─────────────
    def _plan_combat(self) -> list[Fleet]:
        Log.log_msg(
            f"Switching to Fleet Preset for {cfg.config.combat.sortie_map.display_name}."
        )

        fleet_list = self._get_fleet_preset(cfg.config.combat.sortie_map.value)
        if fleet_list is None:
            raise FleetPlanError("combat fleet preset not available")

        # Avoiding load process of fleet 2, 3 messing up fleet 1
        # Combat is a property, sort does not saved inside it
        rev_fleet_id = flt.fleets.combat_fleets_id.copy()
        rev_fleet_id.sort(reverse=True)
        fleets = []

        for combat_fleet_id in rev_fleet_id:
            target_fleet_id = 1 if combat_fleet_id == 3 else combat_fleet_id
            fleet = fleet_list[target_fleet_id]
            fleet.fleet_id = combat_fleet_id  # the fleet it is made up in
            fleets.append(fleet)
        return fleets

    def _plan_pvp(self) -> list[Fleet]:
        Log.log_msg("Switching to PvP Preset.")

        fleet_list = self._get_fleet_preset(pvp.pvp.next_pvp_quest.name + "-pvp")
        if fleet_list is None:
            raise FleetPlanError("pvp fleet preset not available")

        fleet = fleet_list[1]
        fleet.fleet_id = 1
        return [fleet]

    def _plan_expedition(self) -> list[Fleet]:
        Log.log_msg("Switching to Exp Preset.")

        fleets = []
        fleet_id = flt.fleets.get_next_exp_fleet_id()

        while fleet_id != None and exp.expedition.exp_for_fleet[fleet_id] != None:
            DEFAULT_FLEET_ID = 1
            expedition = exp.expedition.exp_for_fleet[fleet_id]
            fleet_list = exp.expedition.generated_expedition_fleets.get(expedition)
            if fleet_list is None:
                fleet_list = self._get_fleet_preset(f"D-{expedition.expedition}")

            if fleet_list is None:
                Log.log_error(f"No expedition fleet preset available for {expedition}.")
                raise FleetPlanError(f"no expedition preset for {expedition}")

            fleet = fleet_list[DEFAULT_FLEET_ID]
            fleet.fleet_id = fleet_id
            fleets.append(fleet)
            fleet_id = flt.fleets.get_next_exp_fleet_id(fleet_id)
        return fleets

    def _plan_secretary(self, secretary, purpose) -> list[Fleet]:
        """Only the flagship changes: the other slots, and the equipment, are left as they are."""
        if isinstance(secretary, ShipTypeEnum):
            ship = shp.ships.get_highest_level_ship_by_type(secretary)
            if ship is None:
                raise FleetPlanError(f"no {secretary.display_name} for {purpose}")
            Log.log_msg(
                f"Switching to highest level {secretary.display_name} "
                f"({ship.name_jp}) for {purpose}."
            )
        else:
            ship = shp.ships.get_ship_from_production_id(secretary)
            if ship is None:
                raise FleetPlanError(f"ship {secretary} not found for {purpose}")
            Log.log_msg(f"Switching to {ship.name_jp} for {purpose}.")

        fleet = Fleet(1, FleetEnum.COMBAT, False, keep_equipment=True, keep_rest=True)
        fleet.ships = [ship]
        return [fleet]

    # ───────────── helpers ─────────────
    def _set_next_combat_preset(self):
        if len(cfg.config.combat.fleet_presets) > 0:
            self.next_combat_preset = choice(cfg.config.combat.fleet_presets)

    def _get_next_preset_id(self, context):
        preset_id = None
        if context == "combat":
            preset_id = self.next_combat_preset
        elif context == "pvp":
            preset_id = cfg.config.pvp.fleet_preset
        elif context == "factory_develop" or context == "factory_build":
            preset_id = AUTO_PRESET
        elif context == "expedition":
            preset_id = AUTO_PRESET
        return preset_id

    def _get_fleet_preset(self, key: str):
        """
        method to get the preset for combat or expedition
        input:
            key(string): the name of combat map(ex. Bm2-1-1)
        """
        fleet_list = flt.fleets.get_noro6_fleet_preset(key, warn=False)
        if fleet_list is not None:
            return fleet_list
        else:
            if key[0] == "B" or key[0] == "C":
                quest_end = key.find("-")

                Log.log_warn(
                    f"Preset {str(key)} not found, use default {key[0] + key[quest_end:]}"
                )
                key = key[0] + key[quest_end:]
            return flt.fleets.get_noro6_fleet_preset(key)


fleet_presets = FleetPresetsCore()
