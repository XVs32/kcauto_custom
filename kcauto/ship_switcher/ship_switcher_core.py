"""Driver of the fleet composition screen: mechanism only, no policy.

It knows how to put a ship in a slot, remove a ship, and pick a row of the ship / equipment lists.
*What* the fleet should look like is decided by fleet_switcher (presets, ship rotation); this module
reads no config, no rules, and does nothing after the clicks (the caller refreshes the home screen etc.).
"""

from util.pyvisauto import Region

import fleet.fleet_core as flt

import nav.nav as nav
import ships.equipment_core as equ
import ships.ships_core as shp
from ships.ship import Ship
import util.kca as kca_u
from constants import EXACT, NEAR_EXACT
from util.logger import Log


class ShipSwitcherCore(object):
    current_page = 1

    SHIP_MODE = 1
    EQUIPMENT_MODE = 2
    EQUIPMENT_SHIP_MODE = 3
    REINFORCEMENT_MODE = 4

    def __init__(self):
        Log.log_debug_1("Initializing Ship Switcher core.")

    def goto(self):
        nav.navigate.to("fleetcomp")
        self.reset_page()

    def reset_page(self):
        """Forget the list page: call it whenever a list is (re)opened from its first page."""
        self.current_page = 1

    def ships_in_list_order(self) -> list[Ship]:
        """All ships in the order of the in-game ship list (level descending)."""
        temp_list = sorted(
            shp.ships.ship_pool.values(),
            key=lambda item: (item.sort_id, item.production_id),
        )
        return sorted(temp_list, key=lambda s: s.level, reverse=True)

    def apply(self, actions) -> bool:
        """
        Run switch actions in order (objects with ``slot`` and ``ship``; ship None = remove).

        Later actions were computed assuming the previous one succeeded, so stop at the first
        failure and let the caller plan again next cycle. Returns True when all actions ran.
        """
        for action in actions:
            if not self.switch_slot(action.slot, action.ship):
                Log.log_warn(
                    f"Switch of slot {action.slot} failed; aborting remaining switches."
                )
                return False
        return True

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

    # ───────────── GUI operations (unchanged) ─────────────
    def _get_ship_list_index(self, ship: Ship):
        ship_list = self.ships_in_list_order()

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
    def _local_ships_sorted_by_class(self) -> list[Ship]:
        return sorted(
            [shp.ships.ship_pool[s] for s in shp.ships.ship_pool],
            key=lambda ship: (ship.sort_id, ship.production_id),
        )


ship_switcher = ShipSwitcherCore()
