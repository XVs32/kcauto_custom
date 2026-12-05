from util.pyvisauto import Region

import fleet.fleet_core as flt

import api.api_core as api
from kca_enums.kcsapi_paths import KCSAPIEnum
import combat.combat_core as com
import config.config_core as cfg
import nav.nav as nav
import repair.repair_core as rep
import ships.equipment_core as equ
import ships.ships_core as shp
from ships.ship import Ship
import util.kca as kca_u
from util.json_data import JsonData
from constants import EXACT, NEAR_EXACT
from ship_switcher.rule_engine import (
    PlanContext,
    RuleError,
    diff,
    parse_rules,
    plan,
)
from util.logger import Log

MAX_SLOTS = 6

# JsonData paths ('|' separates the folders)
RULES_FILE = "configs|ship_switcher_rules.json"
TEMPLATE_RULES_FILE = "template|configs|ship_switcher_rules.json"

class ShipSwitcherCore(object):
    ruleset = None
    profile = None
    _load_attempted = False
    current_page = 1
    DUMMY = -1  # kept for legacy callers

    SHIP_MODE = 1
    EQUIPMENT_MODE = 2
    EQUIPMENT_SHIP_MODE = 3
    REINFORCEMENT_MODE = 4

    def __init__(self):
        Log.log_debug_1("Initializing Ship Switcher core.")
        self.reload_rules()

    # ───────────── rule loading ─────────────
    def reload_rules(self):
        """(Re)load Ship Switcher rules.

        Load configs/ship_switcher_rules.json. When it does not exist, create it from
        template/configs/ship_switcher_rules.json first, so later official updates to the
        template never touch the user's file.
        On error, disable the switcher instead of crashing the bot.
        """
        self.ruleset = self.profile = None
        self._load_attempted = False

        ss_cfg = cfg.config.ship_switcher
        if not ss_cfg.enabled:
            return

        self._load_attempted = True
        name = getattr(ss_cfg, "profile", None)

        try:
            try:
                data = JsonData.load_json(RULES_FILE)
            except FileNotFoundError:
                Log.log_warn("ship_switcher_rules.json not found, creating it from the template.")
                data = JsonData.load_json(TEMPLATE_RULES_FILE)
                JsonData.dump_json(data, RULES_FILE)

            self.ruleset = parse_rules(data)
            self.profile = self.ruleset.get(name)
            Log.log_msg(f"Ship Switcher profile: {name}")
        except (RuleError, OSError, ValueError) as e:
            self.ruleset = self.profile = None
            Log.log_error(f"Ship Switcher rules not loaded: {e}")

    # ───────────── planning (pure logic, no GUI) ─────────────
    def _build_context(self) -> PlanContext:
        fleet_ships = list(flt.fleets.fleets[flt.fleets.ACTIVE_FLEET_KEY][1].ships)
        active_ids = {s.production_id for s in fleet_ships}
        other_ids = {s.production_id for s in flt.fleets.ships_in_fleets} - active_ids
        repairing = set(rep.repair.ships_under_repair)

        pool = [
            s
            for s in self._local_ships_sorted_by_levels
            if s.production_id in active_ids
            or (s.production_id not in other_ids and s.production_id not in repairing)
        ]
        return PlanContext(fleet_ships, pool, len(repairing))

    def get_ship_switch_list(self):
        """
        Return the actions to execute in order:
          {"slot_id": int, "ship": Ship | None (None = remove), "idx": -1 (remove) | None}
        An empty list means the fleet already satisfies the rules; nothing to do.
        """
        if not cfg.config.ship_switcher.enabled:
            return []
        if not self._load_attempted:  # enabled after startup: load the rules lazily
            self.reload_rules()
        if self.profile is None:
            return []

        ctx = self._build_context()
        variant, target = plan(self.profile, ctx, MAX_SLOTS)

        if target is None:
            Log.log_debug_1(f"Ship Switcher: no applicable plan (variant={variant}).")
            return []
        if not target:
            Log.log_warn("Ship Switcher: plan would empty the fleet; aborted.")
            return []

        actions = diff(ctx.fleet, target)
        if actions:
            Log.log_msg(f"Need to switch ships (variant: {variant}).")
        return [
            {
                "slot_id": a.slot,
                "ship": a.ship,
                "idx": -1 if a.ship is None else None,
            }
            for a in actions
        ]

    # ───────────── execution ─────────────
    def switch_slot(self, slot, ship: Ship):
        """
        method to switch a slot to a specified ship
        Args:
            slot (int): slot number to switch, from 1 to 6, 7 for flagship reinforcement slot
            ship (Ship): ship to switch in, if None, will remove the ship in this slot
        """
        if ship is not None and ship.api_id == 0:
            Log.log_warn("No ship specified to switch in.")
            return False

        if not self._select_switch_button(slot):
            return False

        if ship is None:
            self._select_remove_button()
        else:
            ship_idx = self._get_ship_list_index(ship)
            kca_u.kca.sleep(1)
            self._reset_shiplist()
            self.select_replacement_row(ship_idx, ship)
            kca_u.kca.sleep(1)
            if not self._switch_ship():
                return False
        return True

    def switch_ships(self, switch_list):
        for info in switch_list:
            if not self.switch_slot(info["slot_id"], info["ship"]):
                # Later actions were computed assuming the previous one succeeded, so abort and re-plan next cycle
                Log.log_warn(
                    f"Switch of slot {info['slot_id']} failed; aborting remaining switches."
                )
                break

        """Check if next combat possible, since new ship is switched in"""
        """Refresh home to update ship list"""
        if switch_list:
            com.combat.set_next_sortie_time(override=True)
            nav.navigate.to("refresh_home")
            api.api.update_from_api({KCSAPIEnum.PORT})

    def goto(self):
        nav.navigate.to("fleetcomp")
        self.current_page = 1

    # ───────────── GUI operations (unchanged from the old version) ─────────────
    def _get_ship_list_index(self, ship: Ship):
        ship_list = self._local_ships_sorted_by_levels

        for i in range(len(ship_list)):
            if ship_list[i].production_id == ship.production_id:
                return i

        raise ValueError("Can not find the specified ship")

    def _select_switch_button(self, slot_id):

        Log.log_debug_1(f"Selecting switch button for slot {slot_id}.")

        if slot_id == 7:
            next_region = Region(668, 650, 32, 32)
            kca_u.kca.click(next_region)
            slot_id = 5

        zero_idx = slot_id - 1

        slot_button_region = Region(
            550 + ((zero_idx % 2) * 513),
            295 + ((zero_idx // 2) * 168),
            125,
            55,
        )
        if kca_u.kca.exists(slot_button_region, "shipswitcher|shiplist_button.png"):
            kca_u.kca.click_existing(
                slot_button_region, "shipswitcher|shiplist_button.png"
            )
        else:
            return False

        kca_u.kca.wait_vanish(slot_button_region, "shipswitcher|shiplist_button.png")
        kca_u.kca.r["top"].hover()

        return True

    def _select_remove_button(self):
        slot_button_region = Region(1100, 650, 100, 50)
        kca_u.kca.click_existing(
            slot_button_region, "shipswitcher|shiplist_shipremove_button.png"
        )
        kca_u.kca.wait_vanish(
            slot_button_region, "shipswitcher|shiplist_shipremove_button.png"
        )
        kca_u.kca.r["top"].hover()

    def _reset_shiplist(self):
        if not kca_u.kca.exists(
            "upper_right", "shipswitcher|shiplist_quick_tab_all.png", EXACT
        ):
            kca_u.kca.click_existing(
                "upper_right",
                "shipswitcher|shiplist_quick_tab_none.png",
                NEAR_EXACT,
                cached=True,
            )
        while not kca_u.kca.exists(
            "upper_right", "shipswitcher|shiplist_sort_level.png"
        ):
            kca_u.kca.click_existing(
                "upper_right", "shipswitcher|shiplist_sort_arrow.png", cached=True
            )
            kca_u.kca.sleep(0.1)

    def select_replacement_row(self, row_idx, ship: Ship = None, mode=SHIP_MODE):
        target_page = (row_idx // 10) + 1

        if mode == self.SHIP_MODE:
            if ship == None:
                Log.log_msg(
                    f"Selecting {row_idx}"
                    f"(From pg{self.current_page} to pg{target_page})."
                )
            else:
                Log.log_msg(
                    f"Selecting lvl{ship.level} {ship.name} "
                    f"(pg{target_page}#{row_idx})."
                )

            tot_pages = (shp.ships.ship_count - 1) // 10 + 1
            offset_mode = nav.navigate_list.OP_MODE_SHIPCOMP

            row_region = Region(590, 225 + (row_idx % 10 * 43), 435, 34)

        elif mode == self.EQUIPMENT_MODE:
            Log.log_debug_1(
                f"Selecting {row_idx}(From pg{self.current_page} to pg{target_page})."
            )

            tot_pages = (
                len(equ.equipment.equipment_pool[equ.equipment.FREE]) - 1
            ) // 10 + 1
            offset_mode = nav.navigate_list.OP_MODE_EQUIPMENT

            row_region = Region(590, 195 + 5 + (row_idx % 10 * 45), 435, 34)

        elif mode == self.REINFORCEMENT_MODE:
            self.current_page = 1
            Log.log_debug_1(
                f"Selecting {row_idx}(From pg{self.current_page} to pg{target_page})."
            )
            if ship == None:
                Log.log_error("Ship must be specified for reinforcement mode.")
            tot_pages = (
                len(equ.equipment.get_reinforce_equipment_list(ship)) - 1
            ) // 10 + 1
            Log.log_debug_1(f"Total pages for reinforcement equipment: {tot_pages}")

            offset_mode = nav.navigate_list.OP_MODE_EQUIPMENT

            row_region = Region(590, 195 + 5 + (row_idx % 10 * 45), 435, 34)
        elif mode == self.EQUIPMENT_SHIP_MODE:
            self.current_page = equ.equipment.current_ship_list_page
            equ.equipment.current_ship_list_page = target_page
            Log.log_msg(
                f"Selecting lvl{ship.level} {ship.name}"
                f"(From pg{self.current_page} to pg{target_page}#{row_idx})."
            )

            tot_pages = (len(flt.fleets.ships_not_in_fleets) - 1) // 10 + 1

            offset_mode = nav.navigate_list.OP_MODE_EQUIPMENT_SHIP

            row_region = Region(187, 201 + (row_idx % 10 * 45), 260, 37)

        kca_u.kca.sleep(0.5)

        nav.navigate_list.to_page(
            tot_pages, self.current_page, target_page, offset_mode
        )
        self.current_page = target_page

        kca_u.kca.click(row_region)
        kca_u.kca.r["top"].hover()

        if mode == self.SHIP_MODE:
            kca_u.kca.wait("lower_right", "shipswitcher|shiplist_shipmenu.png")
        elif mode == self.EQUIPMENT_MODE:
            kca_u.kca.wait("lower_right", "shipswitcher|shiplist_shipswitch_button.png")
        elif mode == self.REINFORCEMENT_MODE:
            kca_u.kca.wait("lower_right", "shipswitcher|shiplist_shipswitch_button.png")

    def _switch_ship(self):

        retry = 0

        while retry < 5:
            if kca_u.kca.exists(
                "lower_right",
                "shipswitcher|shiplist_shipswitch_button_unable.png",
                similarity=NEAR_EXACT,
            ):
                Log.log_warn("Could not switch to selected ship.")
                return False
            elif kca_u.kca.exists(
                "lower_right",
                "shipswitcher|shiplist_shipswitch_button.png",
                cached=True,
                similarity=NEAR_EXACT,
            ):
                kca_u.kca.click_existing(
                    "lower_right",
                    "shipswitcher|shiplist_shipswitch_button.png",
                    cached=True,
                    similarity=NEAR_EXACT,
                )
                kca_u.kca.r["top"].hover()
                kca_u.kca.wait("right", "shipswitcher|shiplist_button.png")
                return True
            else:
                kca_u.kca.sleep(1)
                retry += 1

        Log.log_warn("Switch button not found after retries.")
        return False

    @property
    def _local_ships_sorted_by_levels(self) -> list[Ship]:

        temp_list = sorted(
            shp.ships.ship_pool.values(),
            key=lambda item: (item.sort_id, item.production_id),
        )
        temp_list = sorted(temp_list, key=lambda s: s.level, reverse=True)

        return temp_list

    @property
    def _local_ships_sorted_by_class(self) -> list[Ship]:
        return sorted(
            [shp.ships.ship_pool[s] for s in shp.ships.ship_pool],
            key=lambda ship: (ship.sort_id, ship.production_id),
        )

ship_switcher = ShipSwitcherCore()